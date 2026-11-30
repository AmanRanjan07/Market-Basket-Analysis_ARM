import json
import math
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

import main as ai_main
from enhanced_mba import (
    BVSWeightProfile,
    EnhancedMBAConfig,
    PHASE6_SCHEMA_VERSION,
    compute_composite_bvs,
    generate_eligible_candidates,
    validate_bvs_fixture,
    validate_novelty_fixture,
    validate_profitability_fixture,
    validate_stability_fixture,
)
from enhanced_mba.artifacts import Phase6ArtifactError, load_phase6_artifact
from enhanced_mba.config import DEFAULT_PHASE6_ARTIFACT_ROOT

HEADERS = {"X-Internal-Secret": "test_internal_secret_phase6_987654"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "test_internal_secret_phase6_987654")
    monkeypatch.setenv("ALLOW_LEGACY_PICKLE_LOAD", "false")
    return TestClient(ai_main.app)


def test_exact_mathematical_fixtures():
    bvs = validate_bvs_fixture()
    assert bvs["all_checks_passed"] is True
    assert math.isclose(bvs["full_bvs"], 0.7825, abs_tol=1e-12)
    assert bvs["full_bvs_100"] == 78.25

    prof = validate_profitability_fixture()
    assert prof["all_checks_passed"] is True
    assert prof["unit_gross_profit"] == 50.0
    assert math.isclose(prof["gross_margin_ratio"], 0.25, abs_tol=1e-12)

    stab = validate_stability_fixture()
    assert stab["all_checks_passed"] is True
    assert stab["consistent_rule_stability"] == 1.0
    assert stab["single_window_rule_available"] is False

    nov = validate_novelty_fixture()
    assert nov["all_checks_passed"] is True
    assert nov["product_a_bits"] == 2.0
    assert nov["product_b_bits"] == 4.0


def test_weight_profile_and_missing_component_renormalization():
    with pytest.raises(ValueError):
        BVSWeightProfile(
            name="bad_neg",
            description="neg",
            association_strength=0.5,
            customer_relevance=-0.1,
            profitability=0.3,
            stability=0.1,
            novelty=0.1,
            temporal_relevance=0.1,
        )
    with pytest.raises(ValueError):
        BVSWeightProfile(
            name="bad_sum",
            description="sum",
            association_strength=0.5,
            customer_relevance=0.2,
            profitability=0.1,
            stability=0.1,
            novelty=0.05,
            temporal_relevance=0.0,
        )

    wp = BVSWeightProfile(
        name="custom",
        description="test",
        association_strength=0.30,
        customer_relevance=0.25,
        profitability=0.15,
        stability=0.10,
        novelty=0.10,
        temporal_relevance=0.10,
    )
    # Only A available -> weight renormalizes to 1.0, score = A
    only_a = compute_composite_bvs({"association_strength": 0.62}, wp)
    assert only_a["valid"] is True
    assert math.isclose(only_a["bvs"], 0.62, abs_tol=1e-12)
    assert math.isclose(only_a["evidence_coverage"], 0.30, abs_tol=1e-12)

    # A missing with require_association_strength=True -> invalid
    no_a = compute_composite_bvs({"customer_relevance": 0.9}, wp, require_association_strength=True)
    assert no_a["valid"] is False
    assert no_a["bvs"] is None


def test_candidate_generation_integrity_and_namespace_isolation():
    rules = [
        # Valid single-item antecedent rule
        {
            "rule_id": "R1",
            "antecedent": ["basketiq:BIQ-001"],
            "consequent": ["basketiq:BIQ-044"],
            "confidence": 0.45,
            "lift": 2.1,
            "support": 0.03,
            "combined_support_count": 200,
        },
        # Overlap targeting same consequent with lower confidence -> should NOT sum confidences!
        {
            "rule_id": "R2",
            "antecedent": ["basketiq:BIQ-023"],
            "consequent": ["basketiq:BIQ-044"],
            "confidence": 0.30,
            "lift": 1.8,
            "support": 0.02,
            "combined_support_count": 150,
        },
        # Multi-item antecedent NOT fully present when basket=[BIQ-001, BIQ-023] unless BIQ-999 also present
        {
            "rule_id": "R3",
            "antecedent": ["basketiq:BIQ-001", "basketiq:BIQ-999"],
            "consequent": ["basketiq:BIQ-018"],
            "confidence": 0.80,
            "lift": 3.0,
            "support": 0.015,
            "combined_support_count": 100,
        },
        # Multi-item consequent invalid for singleton SKU recommendation
        {
            "rule_id": "R4",
            "antecedent": ["basketiq:BIQ-001"],
            "consequent": ["basketiq:BIQ-018", "basketiq:BIQ-091"],
            "confidence": 0.60,
            "lift": 2.5,
            "support": 0.02,
            "combined_support_count": 120,
        },
        # Foreign namespace must be filtered cleanly
        {
            "rule_id": "R5",
            "antecedent": ["basketiq:BIQ-001"],
            "consequent": ["instacart:24852"],
            "confidence": 0.90,
            "lift": 4.0,
            "support": 0.05,
            "combined_support_count": 300,
        },
    ]
    res = generate_eligible_candidates(
        basket_canonical_ids=["basketiq:BIQ-001", "basketiq:BIQ-023"],
        rules=rules,
        dataset_id="basketiq_synthetic",
        active_skus={"BIQ-044", "BIQ-018", "BIQ-091"},
        catalogue_skus={"BIQ-044", "BIQ-018", "BIQ-091", "BIQ-001", "BIQ-023"},
    )
    assert len(res["candidates"]) == 1
    c = res["candidates"][0]
    assert c["canonical_product_id"] == "basketiq:BIQ-044"
    assert c["primary_rule"]["rule_id"] == "R1"
    assert math.isclose(c["primary_rule"]["confidence"], 0.45, abs_tol=1e-12)  # Never summed!
    assert c["supporting_rule_count"] == 2


def test_phase6_artifacts_schema_leakage_and_legacy_honesty():
    meta = load_phase6_artifact("basketiq_synthetic", "model_metadata.json")
    assert meta["schema_version"] == PHASE6_SCHEMA_VERSION
    assert meta["held_out_test_set_status"] == "UNTOUCHED_STRICTLY_RESERVED_FOR_FINAL_PHASE_EVALUATION"
    assert meta["test_transactions_excluded"] == 1905

    val = load_phase6_artifact("basketiq_synthetic", "validation_results.json")
    sm = val["split_metadata"]
    assert sm["sub_train_transactions"] == 6096
    assert sm["sub_val_transactions"] == 1524
    assert sm["strict_chronological_disjointness"] is True
    assert sm["sub_train_max_timestamp_utc"] < sm["sub_val_min_timestamp_utc"]
    assert sm["held_out_test_transactions_untouched"] == 1905

    # Verify legacy dataset honesty: missing cost & timestamps => S & P unavailable
    leg_avail = load_phase6_artifact("legacy_instacart", "component_availability.json")
    assert leg_avail["components"]["P_profitability"]["available"] is False
    assert leg_avail["components"]["S_stability"]["available"] is False

    # Zero unsafe pickle files anywhere in data/artifacts/phase6
    pickle_files = list(DEFAULT_PHASE6_ARTIFACT_ROOT.rglob("*.pkl")) + list(DEFAULT_PHASE6_ARTIFACT_ROOT.rglob("*.pickle"))
    assert pickle_files == []

    # Path traversal blocked
    with pytest.raises(Phase6ArtifactError):
        load_phase6_artifact("basketiq_synthetic", "../secret.json")


def test_fastapi_phase6_endpoints_security_and_cost_isolation(client):
    # Auth required
    r_unauth = client.get("/enhanced-mba/configurations")
    assert r_unauth.status_code in (401, 403)

    # Configurations & metadata
    r_cfg = client.get("/enhanced-mba/configurations", headers=HEADERS)
    assert r_cfg.status_code == 200
    assert "balanced" in r_cfg.json()["weightProfiles"]

    r_meta = client.get("/enhanced-mba/metadata?datasetId=basketiq_synthetic", headers=HEADERS)
    assert r_meta.status_code == 200
    assert len(r_meta.json()["demoArchetypes"]) == 5

    # Public recommendation endpoint with includeAdminBreakdown=False MUST NOT expose cost/margin/adminBreakdown
    r_pub = client.post(
        "/enhanced-mba/recommend",
        headers=HEADERS,
        json={
            "datasetId": "basketiq_synthetic",
            "basketItems": ["BIQ-001"],
            "contextKey": "period:MORNING",
            "mode": "enhanced_mba",
            "limit": 4,
            "includeAdminBreakdown": False,
        },
    )
    assert r_pub.status_code == 200
    pub_data = r_pub.json()
    assert len(pub_data["recommendations"]) > 0
    for rec in pub_data["recommendations"]:
        assert "adminBreakdown" not in rec
        dumped = json.dumps(rec).lower()
        assert "costprice" not in dumped
        assert "grossmargin" not in dumped
        assert "unitgrossprofit" not in dumped

    # Admin compare endpoint includes full 6-component reconciliation & SYNTHETIC_DEMO provenance
    r_comp = client.post(
        "/enhanced-mba/compare",
        headers=HEADERS,
        json={
            "datasetId": "basketiq_synthetic",
            "basketItems": ["BIQ-001"],
            "customerId": "basketiq_synthetic:SYN-CUST-0338",
            "contextKey": "period:MORNING",
            "weightProfile": "business_oriented",
            "limit": 5,
        },
    )
    assert r_comp.status_code == 200
    comp_data = r_comp.json()
    assert len(comp_data["enhancedRecommendations"]) > 0
    first = comp_data["enhancedRecommendations"][0]
    bd = first["adminBreakdown"]
    assert bd["profitabilityDetails"]["costPriceSource"] == "SYNTHETIC_DEMO"
    assert math.isclose(bd["bvs100"], first["businessValueScore100"], abs_tol=1e-6)

    # Invalid custom weights rejected cleanly with HTTP 400
    r_bad_w = client.post(
        "/enhanced-mba/recommend",
        headers=HEADERS,
        json={
            "datasetId": "basketiq_synthetic",
            "basketItems": ["BIQ-001"],
            "customWeights": {
                "association_strength": 0.5,
                "customer_relevance": 0.5,
                "profitability": 0.5,
                "stability": 0.0,
                "novelty": 0.0,
                "temporal_relevance": 0.0,
            },
        },
    )
    assert r_bad_w.status_code == 400
