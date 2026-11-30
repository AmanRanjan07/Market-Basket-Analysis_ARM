import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

import main as ai_main
from intelligence import (
    IntelligenceConfig,
    Phase5ArtifactError,
    build_customer_profiles,
    compare_rfm_and_kmeans,
    compute_customer_and_segment_affinities,
    compute_relevance_features,
    compute_rfm_and_segments,
    fit_kmeans_segmentation,
    load_phase5_artifact,
    load_training_intelligence_data,
    map_hour_to_period,
    predict_nearest_centroid,
    resolve_cold_start_profile,
    validate_rfm_fixture,
    validate_temporal_fixture,
)
from intelligence.validation import _build_loaded_from_tx_rows

HEADERS = {"X-Internal-Secret": "test_internal_secret_phase5_012345"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "test_internal_secret_phase5_012345")
    monkeypatch.setenv("ALLOW_LEGACY_PICKLE_LOAD", "false")
    return TestClient(ai_main.app)


def test_hand_calculated_rfm_and_temporal_fixtures_exact():
    rfm_res = validate_rfm_fixture()
    assert rfm_res["all_checks_passed"] is True
    assert rfm_res["recency_days"] == 6.0
    assert rfm_res["frequency"] == 3
    assert rfm_res["monetary"] == 1000.0

    temp_res = validate_temporal_fixture()
    assert temp_res["all_checks_passed"] is True
    assert math.isclose(temp_res["global_probability"], 0.20, abs_tol=1e-9)
    assert math.isclose(temp_res["morning_probability"], 0.30, abs_tol=1e-9)
    assert math.isclose(temp_res["temporal_affinity_ratio"], 1.50, abs_tol=1e-9)


def test_shopping_period_boundaries_exhaustive():
    expected = (
        [(h, "EARLY_MORNING") for h in range(0, 6)]
        + [(h, "MORNING") for h in range(6, 12)]
        + [(h, "AFTERNOON") for h in range(12, 17)]
        + [(h, "EVENING") for h in range(17, 21)]
        + [(h, "NIGHT") for h in range(21, 24)]
    )
    for hour, period in expected:
        assert map_hour_to_period(hour) == period
    with pytest.raises(ValueError):
        map_hour_to_period(24)


def test_rfm_tied_quantiles_and_missing_attributes_legacy():
    # Verify legacy dataset stays PARTIAL_RF_BEHAVIOURAL without fabricated spend/recency
    leg_data = load_training_intelligence_data("legacy_instacart")
    assert leg_data.rfm_capability == "PARTIAL_RF_BEHAVIOURAL"
    assert leg_data.has_monetary is False
    assert leg_data.has_calendar_dates is False
    assert leg_data.total_training_customers == 75
    assert leg_data.total_training_transactions == 225

    cfg = IntelligenceConfig(dataset_id="legacy_instacart")
    profiles = build_customer_profiles(leg_data, cfg)
    rfm = compute_rfm_and_segments(profiles, cfg)
    assert rfm["eligible_customers"] == 75
    assert all(r["monetary"] is None and r["recency_days"] is None for r in rfm["rfm_records"])
    assert rfm["distributions"]["monetary"] is None


def test_kmeans_clustering_edge_cases_and_json_reconstruction():
    # Insufficient customers (< 4) handled gracefully
    few_rows = [
        {"canonical_transaction_id": "O1", "canonical_customer_id": "C1", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 1, "unit_price": 100.0, "transaction_timestamp": "2026-01-01T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None},
        {"canonical_transaction_id": "O2", "canonical_customer_id": "C2", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 2, "unit_price": 100.0, "transaction_timestamp": "2026-01-02T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None},
    ]
    few_loaded = _build_loaded_from_tx_rows(few_rows, "few_fx", "2026-01-31T10:00:00+05:30")
    cfg = IntelligenceConfig(dataset_id="few_fx")
    few_prof = build_customer_profiles(few_loaded, cfg)
    few_cl = fit_kmeans_segmentation(few_prof, few_loaded.items_df, cfg)
    assert few_cl["status"] == "INSUFFICIENT_CUSTOMERS"

    # Full synthetic model artifact centroid parity check
    model_art = load_phase5_artifact("basketiq_synthetic", "clustering_model.json")
    assign_art = load_phase5_artifact("basketiq_synthetic", "cluster_assignments.json")
    prof_art = load_phase5_artifact("basketiq_synthetic", "customer_profiles.json")
    assert len(assign_art["assignments"]) == 954
    assign_map = {a["canonical_customer_id"]: a["cluster_id"] for a in assign_art["assignments"]}

    # Verify JSON nearest-centroid matches assignment for sample + full set
    matches = sum(
        1 for p in prof_art["profiles"]
        if predict_nearest_centroid(p, model_art) == assign_map[p["canonical_customer_id"]]
    )
    assert matches == 954


def test_leakage_prevention_and_phase4_preserved():
    with pytest.raises(ValueError):
        IntelligenceConfig(dataset_id="basketiq_synthetic", split_name="test")

    # Verify training split only loaded 954 active customers (excluding 17 post-cutoff test-only customers)
    meta = load_phase5_artifact("basketiq_synthetic", "model_metadata.json")
    assert meta["total_training_customers"] == 954
    assert meta["total_training_transactions"] == 7620
    assert meta["test_transactions_excluded"] == 1905

    # Verify Phase 4 baseline artifacts still intact & unchanged
    p4_meta = json.loads(Path("data/artifacts/phase4/basketiq_synthetic/fp_growth/model_metadata.json").read_text(encoding="utf-8"))
    assert p4_meta["frequent_itemset_count"] == 272
    assert p4_meta["rule_count"] == 164


def test_cold_start_and_relevance_features_bounded():
    no_hist = resolve_cold_start_profile("app_user:999", None)
    assert no_hist["history_tier"] == "NO_HISTORY"
    assert no_hist["personalized_evidence_available"] is False
    assert "current basket" in no_hist["explanation"].lower()

    lim_hist = resolve_cold_start_profile("app_user:10", {"total_orders": 2})
    assert lim_hist["history_tier"] == "LIMITED_HISTORY"

    est_hist = resolve_cold_start_profile("app_user:11", {"total_orders": 7})
    assert est_hist["history_tier"] == "ESTABLISHED_HISTORY"

    rel = compute_relevance_features(
        candidate_product_ids=["basketiq:BIQ-001", "basketiq:BIQ-051"],
        canonical_customer_id="app_user:999",
        profile=None,
        rfm_record=None,
        customer_prod_affinities=[],
        customer_cat_affinities=[],
        segment_product_penetration={"basketiq:BIQ-001": 0.25},
        product_lookup={
            "basketiq:BIQ-001": {"product_name": "Basmati Rice", "category_slug": "staples-essentials"},
            "basketiq:BIQ-051": {"product_name": "Toned Milk", "category_slug": "dairy-breakfast"},
        },
    )
    assert rel["cold_start_state"]["history_tier"] == "NO_HISTORY"
    for feat in rel["features"]:
        assert 0.0 <= feat["illustrative_relevance_assumption"] <= 1.0


def test_category_penetration_avoids_multi_sku_inflation():
    # 1 order containing 3 distinct items from same category => category order penetration must be 1/1 = 1.0, never 3.0
    rows = [
        {"canonical_transaction_id": "O1", "canonical_customer_id": "C1", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 2, "unit_price": 50.0, "transaction_timestamp": "2026-01-10T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None},
        {"canonical_transaction_id": "O1", "canonical_customer_id": "C1", "source_dataset": "fx", "canonical_product_id": "P2", "quantity": 1, "unit_price": 50.0, "transaction_timestamp": "2026-01-10T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None},
        {"canonical_transaction_id": "O1", "canonical_customer_id": "C1", "source_dataset": "fx", "canonical_product_id": "P3", "quantity": 1, "unit_price": 50.0, "transaction_timestamp": "2026-01-10T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None},
    ]
    loaded = _build_loaded_from_tx_rows(rows, "cat_fx", "2026-01-31T10:00:00+05:30")
    cfg = IntelligenceConfig(dataset_id="cat_fx", min_segment_customers=5)
    profs = build_customer_profiles(loaded, cfg)
    rfm = compute_rfm_and_segments(profs, cfg)
    cl = fit_kmeans_segmentation(profs, loaded.items_df, cfg)
    aff = compute_customer_and_segment_affinities(loaded, profs, rfm, cl, cfg)
    cat_entry = aff["customer_category_affinity"]["C1"][0]
    assert cat_entry["basket_penetration"] == 1.0
    assert cat_entry["order_count"] == 1


@pytest.mark.parametrize(
    "method,path,payload",
    [
        ("GET", "/intelligence/metadata?dataset_id=basketiq_synthetic", None),
        ("GET", "/intelligence/segments?dataset_id=basketiq_synthetic", None),
        ("GET", "/intelligence/clusters?dataset_id=basketiq_synthetic", None),
        ("GET", "/intelligence/customer-profile/basketiq_synthetic:SYN-CUST-0001?dataset_id=basketiq_synthetic", None),
        ("GET", "/intelligence/temporal-summary?dataset_id=basketiq_synthetic", None),
        ("GET", "/intelligence/temporal-products?dataset_id=basketiq_synthetic&context_type=period", None),
        ("POST", "/intelligence/relevance-features", {"datasetId": "basketiq_synthetic", "candidateProductIds": ["basketiq:BIQ-001"]}),
        ("POST", "/intelligence/context-features", {"datasetId": "basketiq_synthetic", "contextType": "period"}),
    ],
)
def test_phase5_endpoints_enforce_internal_auth(client, method, path, payload):
    assert client.request(method, path, json=payload).status_code == 401
    assert client.request(method, path, json=payload, headers={"X-Internal-Secret": "bad-secret"}).status_code == 401


def test_phase5_endpoints_responses_privacy_and_validation(client):
    r_meta = client.get("/intelligence/metadata?dataset_id=basketiq_synthetic", headers=HEADERS)
    assert r_meta.status_code == 200
    assert r_meta.json()["total_training_customers"] == 954

    r_cl = client.get("/intelligence/clusters?dataset_id=basketiq_synthetic", headers=HEADERS)
    assert r_cl.status_code == 200
    assert r_cl.json()["selected_k"] == 2
    assert r_cl.json()["reconstruction_parity_passed"] is True

    # Unknown customer returns safe cold-start state without fabricating history
    r_unk = client.get("/intelligence/customer-profile/app_user:9999?dataset_id=basketiq_synthetic", headers=HEADERS)
    assert r_unk.status_code == 200
    assert r_unk.json()["found"] is False
    assert r_unk.json()["cold_start_state"]["history_tier"] == "NO_HISTORY"

    # Valid synthetic customer profile contains zero PII keys
    demo_doc = load_phase5_artifact("basketiq_synthetic", "demo_customer_profiles.json")
    sample_cid = demo_doc["archetypes"][0]["canonical_customer_id"]
    r_cust = client.get(f"/intelligence/customer-profile/{sample_cid}?dataset_id=basketiq_synthetic", headers=HEADERS)
    assert r_cust.status_code == 200
    body_text = r_cust.text.lower()
    for pii_field in ('"email"', '"phone"', '"address"', '"password"'):
        assert pii_field not in body_text

    # Cross-dataset collision, path traversal, and invalid temporal context rejected cleanly
    assert client.get("/intelligence/customer-profile/instacart_legacy:1?dataset_id=basketiq_synthetic", headers=HEADERS).status_code == 400
    assert client.get("/intelligence/metadata?dataset_id=../bad", headers=HEADERS).status_code == 400
    assert client.get("/intelligence/temporal-products?dataset_id=basketiq_synthetic&context_type=invalid_ctx", headers=HEADERS).status_code == 400
    assert client.get("/intelligence/segment/NonExistentSegment?dataset_id=basketiq_synthetic", headers=HEADERS).status_code == 404
