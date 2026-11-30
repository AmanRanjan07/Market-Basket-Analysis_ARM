import json
import math
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

import main as ai_main
from mining import (
    ArtifactValidationError,
    MiningConfig,
    RuleIndex,
    TraditionalMBAService,
    compare_fp_growth_vs_eclat,
    compute_rule_metrics,
    generate_association_rules,
    load_mining_artifacts,
    load_training_transactions,
    load_transactions_from_baskets,
    mine_frequent_itemsets_eclat,
    mine_frequent_itemsets_fpgrowth,
    save_mining_artifacts,
    validate_hand_calculated_fixtures,
)
from mining.encoding import build_vertical_tid_sets

HEADERS = {"X-Internal-Secret": "test_internal_secret_phase4_012345"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "test_internal_secret_phase4_012345")
    monkeypatch.setenv("ALLOW_LEGACY_PICKLE_LOAD", "false")
    return TestClient(ai_main.app)


def test_hand_calculated_bread_butter_milk_fixture_exact():
    result = validate_hand_calculated_fixtures()
    assert result["all_checks_passed"] is True
    assert result["parity_passed"] is True
    m = result["bread_to_butter_metrics"]
    assert math.isclose(m["support"], 0.60, abs_tol=1e-12)
    assert math.isclose(m["confidence"], 0.75, abs_tol=1e-12)
    assert math.isclose(m["lift"], 0.9375, abs_tol=1e-12)
    assert math.isclose(m["leverage"], -0.04, abs_tol=1e-12)
    assert math.isclose(m["conviction"], 0.80, abs_tol=1e-12)


def test_fpgrowth_and_eclat_edge_cases_and_parity():
    # Empty dataset
    empty_loaded = load_transactions_from_baskets([], dataset_id="empty_fx")
    cfg_fp = MiningConfig(algorithm="fp_growth", dataset_id="empty_fx", min_support=0.2)
    cfg_ec = cfg_fp.model_copy(update={"algorithm": "eclat"})
    it_fp, _, _ = mine_frequent_itemsets_fpgrowth(empty_loaded.transactions, cfg_fp)
    it_ec, _, _ = mine_frequent_itemsets_eclat(empty_loaded.transactions, cfg_ec)
    assert it_fp == []
    assert it_ec == []

    # Single-item baskets kept in denominator N = 4, only {A} >= 0.5 (2/4=0.5), pair {A,B}=1 (0.25)
    single_loaded = load_transactions_from_baskets(
        [["A"], ["A", "B"], ["C"], ["D", "B"]],
        dataset_id="denom_fx",
    )
    assert single_loaded.total_transactions == 4
    assert single_loaded.single_item_baskets == 2
    parity = compare_fp_growth_vs_eclat(single_loaded, min_support=0.50, min_confidence=0.10, min_lift=0.0)
    assert parity["parity_passed"] is True
    assert parity["fp_growth_itemset_count"] == 2  # A (2) and B (2)
    assert parity["fp_growth_rule_count"] == 0

    # Duplicate items within same basket deduplicated by loader; multi-item antecedent & triple parity
    dup_loaded = load_transactions_from_baskets(
        [
            ["Rice", "Rice", "Dal", "Ghee"],
            ["Rice", "Dal", "Ghee"],
            ["Rice", "Dal"],
            ["Rice", "Ghee"],
            ["Dal", "Ghee"],
        ],
        dataset_id="triple_fx",
    )
    parity_triple = compare_fp_growth_vs_eclat(
        dup_loaded,
        min_support=0.40,
        min_confidence=0.20,
        min_lift=0.5,
        max_itemset_length=3,
    )
    assert parity_triple["parity_passed"] is True
    assert parity_triple["fp_growth_itemset_count"] == 7
    assert parity_triple["fp_growth_rule_count"] > 0

    # max_itemset_length=2 suppresses triples
    parity_len2 = compare_fp_growth_vs_eclat(
        dup_loaded,
        min_support=0.40,
        min_confidence=0.20,
        min_lift=0.5,
        max_itemset_length=2,
        max_antecedent_length=1,
    )
    assert parity_len2["parity_passed"] is True
    assert parity_len2["fp_growth_itemset_count"] == 6


def test_association_metric_mathematical_properties():
    # Perfect confidence (A -> B whenever A appears: 3/3) => infinite conviction handled safely without NaN/Inf
    perfect = compute_rule_metrics(total_transactions=10, antecedent_count=3, consequent_count=5, combined_count=3)
    assert math.isclose(perfect["confidence"], 1.0)
    assert math.isclose(perfect["lift"], 2.0)
    assert perfect["conviction"] is None
    assert perfect["conviction_is_infinite"] is True

    # Independent items: count(A)=4, count(B)=5, count(AB)=2 on N=10 => lift=1.0, leverage=0.0
    indep = compute_rule_metrics(total_transactions=10, antecedent_count=4, consequent_count=5, combined_count=2)
    assert math.isclose(indep["lift"], 1.0, abs_tol=1e-12)
    assert math.isclose(indep["leverage"], 0.0, abs_tol=1e-12)

    # Negative association: count(A)=5, count(B)=5, count(AB)=1 on N=10 => lift=0.4 < 1, leverage=-0.15
    neg = compute_rule_metrics(total_transactions=10, antecedent_count=5, consequent_count=5, combined_count=1)
    assert neg["lift"] < 1.0
    assert neg["leverage"] < 0.0

    # Directional confidence asymmetry: P(B|A) != P(A|B)
    r_ab = compute_rule_metrics(10, antecedent_count=2, consequent_count=5, combined_count=2)
    r_ba = compute_rule_metrics(10, antecedent_count=5, consequent_count=2, combined_count=2)
    assert math.isclose(r_ab["confidence"], 1.0)
    assert math.isclose(r_ba["confidence"], 0.4)
    assert math.isclose(r_ab["lift"], r_ba["lift"])

    with pytest.raises(ValueError):
        compute_rule_metrics(total_transactions=0, antecedent_count=0, consequent_count=0, combined_count=0)


def test_eclat_vertical_tid_sets_independent_and_deterministic():
    txs = [("A", "B"), ("A", "C"), ("B", "C"), ("A", "B", "C")]
    tids = build_vertical_tid_sets(txs)
    assert tids["A"] == frozenset({0, 1, 3})
    assert tids["B"] == frozenset({0, 2, 3})
    assert tids["C"] == frozenset({1, 2, 3})
    cfg = MiningConfig(algorithm="eclat", dataset_id="eclat_unit", min_support=0.5, max_itemset_length=3)
    items1, counts1, diag = mine_frequent_itemsets_eclat(txs, cfg)
    items2, counts2, _ = mine_frequent_itemsets_eclat(txs, cfg)
    assert items1 == items2
    assert counts1[frozenset({"A", "B"})] == 2
    assert counts1[frozenset({"A", "C"})] == 2
    assert counts1[frozenset({"B", "C"})] == 2
    assert diag["algorithm"] == "eclat"


def test_leakage_prevention_and_phase3_dataset_parity():
    # Reject mining on test split via config
    with pytest.raises(ValueError):
        MiningConfig(algorithm="fp_growth", dataset_id="basketiq_synthetic", split_name="test")

    synth_loaded = load_training_transactions("basketiq_synthetic")
    assert synth_loaded.total_transactions == 7620
    assert synth_loaded.test_transactions_excluded == 1905
    assert synth_loaded.leakage_verified is True

    # Parity on actual Phase 4 artifacts metadata & live comparison
    comp = json.loads(Path("data/artifacts/phase4/basketiq_synthetic/algorithm_comparison.json").read_text(encoding="utf-8"))
    assert comp["parity"]["parity_passed"] is True
    assert comp["fp_growth"]["frequent_itemset_count"] == comp["eclat"]["frequent_itemset_count"] == 272
    assert comp["fp_growth"]["association_rule_count"] == comp["eclat"]["association_rule_count"] == 164

    leg_loaded = load_training_transactions("legacy_instacart")
    assert leg_loaded.total_transactions == 225
    assert leg_loaded.test_transactions_excluded == 75
    assert all(item.startswith("legacy_instacart:") for b in leg_loaded.transactions for item in b)


def test_artifact_serialization_validation_and_error_handling(tmp_path):
    loaded = load_transactions_from_baskets(
        [["BIQ-001", "BIQ-002"], ["BIQ-001", "BIQ-002"], ["BIQ-001", "BIQ-003"]],
        dataset_id="artifact_fx",
    )
    cfg = MiningConfig(algorithm="fp_growth", dataset_id="artifact_fx", min_support=0.5, min_confidence=0.2, min_lift=0.5)
    itemsets, counts, diag = mine_frequent_itemsets_fpgrowth(loaded.transactions, cfg)
    rules, r_stats = generate_association_rules(counts, loaded.total_transactions, cfg)
    out_dir = save_mining_artifacts(loaded, cfg, itemsets, rules, r_stats, diag, artifact_root=tmp_path)

    meta, loaded_it, loaded_rules = load_mining_artifacts("artifact_fx", "fp_growth", artifact_root=tmp_path)
    assert meta["rule_count"] == len(loaded_rules)
    assert len(loaded_it) == len(itemsets)

    # Corrupted JSON rejected
    (out_dir / "association_rules.json").write_text("{corrupt json", encoding="utf-8")
    with pytest.raises(ArtifactValidationError):
        load_mining_artifacts("artifact_fx", "fp_growth", artifact_root=tmp_path)

    # Non-finite JSON value rejected on validation
    (out_dir / "association_rules.json").write_text('{"rules": [{"antecedent": ["a"], "consequent": ["b"], "support": NaN}]}', encoding="utf-8")
    with pytest.raises(ArtifactValidationError):
        load_mining_artifacts("artifact_fx", "fp_growth", artifact_root=tmp_path)

    # Path traversal rejected
    with pytest.raises(ValueError):
        load_mining_artifacts("../etc", "fp_growth", artifact_root=tmp_path)


def test_rule_index_and_traditional_mba_service():
    svc = TraditionalMBAService()
    # From genuine basketiq_synthetic discoveries: BIQ-129 recommends BIQ-137 / BIQ-126
    res = svc.recommend(
        basket_items=["BIQ-129"],
        dataset_id="basketiq_synthetic",
        algorithm="fp_growth",
        limit=4,
        active_skus={"BIQ-129", "BIQ-137", "BIQ-126"},
    )
    recs = res["recommendations"]
    assert len(recs) == 2
    assert recs[0]["sku"] == "BIQ-137"
    assert recs[0]["isAssociationRule"] is True
    assert recs[0]["isSynthetic"] is True
    assert "simulated BasketIQ training dataset" in recs[0]["reason"]
    assert recs[0]["confidence"] > 0.30
    # Existing basket item excluded; unavailable SKU filtered out cleanly
    assert all(r["sku"] != "BIQ-129" for r in recs)

    res_filtered = svc.recommend(
        basket_items=["BIQ-129"],
        dataset_id="basketiq_synthetic",
        algorithm="fp_growth",
        limit=4,
        active_skus={"BIQ-129"},  # No eligible candidates active
    )
    assert res_filtered["recommendations"] == []


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("GET", "/mining/algorithms", None),
        ("GET", "/mining/metadata?dataset_id=basketiq_synthetic&algorithm=fp_growth", None),
        ("GET", "/mining/frequent-itemsets?dataset_id=basketiq_synthetic&algorithm=fp_growth", None),
        ("GET", "/mining/rules?dataset_id=basketiq_synthetic&algorithm=fp_growth", None),
        ("POST", "/mining/match-rules", {"basketItems": ["BIQ-129"], "datasetId": "basketiq_synthetic"}),
        ("POST", "/mining/recommendations", {"basketSkus": ["BIQ-129"], "datasetId": "basketiq_synthetic"}),
    ],
)
def test_phase4_mining_endpoints_enforce_internal_auth(client, method, path, payload):
    assert client.request(method, path, json=payload).status_code == 401
    assert client.request(method, path, json=payload, headers={"X-Internal-Secret": "wrong"}).status_code == 401


def test_phase4_mining_endpoints_validation_and_responses(client):
    r_info = client.get("/model/info", headers=HEADERS)
    assert r_info.status_code == 200
    assert "FP-Growth" in r_info.json()["model_type"]

    r_rules = client.get("/mining/rules?dataset_id=basketiq_synthetic&algorithm=eclat&page=1&page_size=5", headers=HEADERS)
    assert r_rules.status_code == 200
    data = r_rules.json()
    assert data["total"] == 164
    assert len(data["items"]) == 5
    rule_id = data["items"][0]["rule_id"]

    r_single = client.get(f"/mining/rules/{rule_id}?dataset_id=basketiq_synthetic&algorithm=eclat", headers=HEADERS)
    assert r_single.status_code == 200
    assert "explanation" in r_single.json()

    # Invalid inputs & path traversal rejected safely
    assert client.get("/mining/rules?dataset_id=../bad&algorithm=fp_growth", headers=HEADERS).status_code == 400
    assert client.get("/mining/rules?dataset_id=basketiq_synthetic&algorithm=apriori", headers=HEADERS).status_code == 400
    assert client.get("/mining/rules?dataset_id=basketiq_synthetic&algorithm=fp_growth&page=0", headers=HEADERS).status_code == 422
    assert client.get("/mining/rules?dataset_id=unknown_ds&algorithm=fp_growth", headers=HEADERS).status_code == 404
