"""Phase 9 Scientific Evaluation, Leakage Audit, Statistical Uncertainty & Analytics API Tests."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main as ai_main
from research_eval.config import EXPERIMENT_ID, PHASE9_ARTIFACTS_DIR
from research_eval.leakage_audit import run_pretest_leakage_audit
from research_eval.metrics import aggregate_corpus_metrics, compute_context_ranking_metrics
from research_eval.service import ResearchDashboardService, sanitize_csv_cell, validate_dataset_id
from research_eval.statistics import (
    compute_customer_cluster_bootstrap_ci,
    paired_customer_cluster_comparison,
)

AUTH_HEADERS = {"X-Internal-Secret": "test_phase9_internal_secret_987654"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "test_phase9_internal_secret_987654")
    monkeypatch.setenv("ASSISTANT_PROVIDER_MODE", "mock")
    return TestClient(ai_main.app)


# --- 1. Exact Mathematical Ranking Metric Verification ---


def test_single_target_hand_calculated_ranking_metrics():
    ranked = ["A", "B", "T", "D", "E"]
    res = compute_context_ranking_metrics(ranked, ["T"], k_values=(3, 5, 10))
    assert res["hit_rate_at_3"] == 1.0
    assert res["precision_at_3"] == pytest.approx(1.0 / 3.0)
    assert res["recall_at_3"] == 1.0
    assert res["ndcg_at_3"] == pytest.approx(1.0 / math.log2(4.0))
    assert res["mrr"] == pytest.approx(1.0 / 3.0)


def test_multi_target_and_duplicate_deduplication_metrics():
    ranked = ["T1", "T1", "X", "T2", "Y"]
    res = compute_context_ranking_metrics(ranked, ["T1", "T2"], k_values=(3, 5))
    # After deduplication: ["T1", "X", "T2", "Y"] -> rank 1 & 3 hit in Top-3 & Top-5
    assert res["hit_rate_at_3"] == 1.0
    assert res["precision_at_3"] == pytest.approx(2.0 / 3.0)
    assert res["recall_at_3"] == 1.0
    assert res["precision_at_5"] == pytest.approx(2.0 / 5.0)
    expected_idcg = 1.0 + 1.0 / math.log2(3.0)
    expected_dcg = 1.0 + 1.0 / math.log2(4.0)
    assert res["ndcg_at_3"] == pytest.approx(expected_dcg / expected_idcg)


def test_empty_slate_metrics_yield_zero():
    res = compute_context_ranking_metrics([], ["T1"], k_values=(3, 5, 10))
    assert res["hit_rate_at_5"] == 0.0
    assert res["precision_at_5"] == 0.0
    assert res["ndcg_at_5"] == 0.0
    assert res["mrr"] == 0.0


def test_corpus_aggregation_dual_denominators():
    ctx_rows = [
        {"covered": True, "metrics": compute_context_ranking_metrics(["A", "T"], ["T"], (5,)), "top_skus": ["A", "T"], "top_categories": ["c1"], "margin_pct": 25.0, "novelty": 0.5, "stability": 0.9},
        {"covered": False, "metrics": compute_context_ranking_metrics([], ["T2"], (5,)), "top_skus": [], "top_categories": []},
    ]
    agg = aggregate_corpus_metrics(ctx_rows, k_values=(5,), total_catalogue_skus=10, total_catalogue_categories=5)
    assert agg["recommendation_availability_rate"] == pytest.approx(0.5)
    assert agg["overall_metrics"]["hit_rate_at_5"] == pytest.approx(0.5)
    assert agg["conditional_on_recommendation_metrics"]["hit_rate_at_5"] == pytest.approx(1.0)


# --- 2. Pre-Test Leakage Audit & Frozen Protocol Consistency ---


def test_leakage_audit_zero_overlap_and_protocol_frozen():
    audit = run_pretest_leakage_audit()
    assert audit["audit_status"] == "PASSED"
    for ds_report in audit["datasets"].values():
        assert ds_report["train_test_tx_id_overlap"] == 0
        assert ds_report["passed"] is True

    proto_path = PHASE9_ARTIFACTS_DIR / "frozen_experimental_protocol.json"
    eval_path = PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json"
    assert proto_path.exists()
    assert eval_path.exists()
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    eval_doc = json.loads(eval_path.read_text(encoding="utf-8"))
    assert proto["experiment_id"] == EXPERIMENT_ID
    assert proto["frozen_configuration_hash"] == eval_doc["frozen_configuration_hash"]


# --- 3. Seeded Cluster-Bootstrap Determinism ---


def test_cluster_bootstrap_deterministic_and_bounded():
    cids = ["c1", "c1", "c2", "c3", "c4", "c5", "c5", "c6"]
    a = [0.0, 0.0, 1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    b = [1.0, 0.0, 1.0, 1.0, 0.0, 1.0, 1.0, 0.0]
    ci1 = compute_customer_cluster_bootstrap_ci(cids, b, seed=42, n_boot=200)
    ci2 = compute_customer_cluster_bootstrap_ci(cids, b, seed=42, n_boot=200)
    assert ci1 == ci2
    assert ci1["ci_low"] <= ci1["mean"] <= ci1["ci_high"]
    cmp = paired_customer_cluster_comparison(cids, a, b, label_a="A", label_b="B", metric_name="HR", seed=42, n_boot=200)
    assert cmp["abs_diff_b_minus_a"] > 0
    assert cmp["n_customers"] == 6


# --- 4. CSV Formula Injection & Dataset Validation Security ---


def test_csv_formula_injection_neutralized():
    assert sanitize_csv_cell("=CMD('calc')") == "'=CMD('calc')"
    assert sanitize_csv_cell("+SUM(A1:A2)") == "'+SUM(A1:A2)"
    assert sanitize_csv_cell("-100") == "'-100"
    assert sanitize_csv_cell("@evil") == "'@evil"
    assert sanitize_csv_cell("Normal Product") == "Normal Product"


def test_dataset_validation_blocks_path_traversal():
    assert validate_dataset_id("basketiq_synthetic") == "basketiq_synthetic"
    with pytest.raises(ValueError):
        validate_dataset_id("../../etc/passwd")


# --- 5. Phase 9 FastAPI Endpoints, Auth & Live BVS Simulation Isolation ---


def test_analytics_endpoints_require_internal_secret(client):
    r_missing = client.get("/analytics/overview")
    assert r_missing.status_code == 401
    r_bad = client.get("/analytics/overview", headers={"X-Internal-Secret": "wrong_secret"})
    assert r_bad.status_code == 401


def test_all_analytics_endpoints_return_expected_payloads(client):
    ov = client.get("/analytics/overview?datasetId=basketiq_synthetic", headers=AUTH_HEADERS)
    assert ov.status_code == 200
    assert ov.json()["counts"]["cleanTransactions"] == 9525

    dq = client.get("/analytics/data-quality?datasetId=basketiq_synthetic", headers=AUTH_HEADERS)
    assert dq.status_code == 200
    assert dq.json()["leakageVerified"] is True

    rules = client.get("/analytics/rules?datasetId=basketiq_synthetic&algorithm=fp_growth&category=ALL&pageSize=10", headers=AUTH_HEADERS)
    assert rules.status_code == 200
    assert rules.json()["total"] == 164
    assert len(rules.json()["items"]) == 10

    net = client.get("/analytics/network?datasetId=basketiq_synthetic&minConfidence=0.2&minLift=1.2", headers=AUTH_HEADERS)
    assert net.status_code == 200
    assert len(net.json()["nodes"]) > 0

    itemsets = client.get("/analytics/itemsets?datasetId=basketiq_synthetic&algorithm=eclat", headers=AUTH_HEADERS)
    assert itemsets.status_code == 200
    assert itemsets.json()["totalItemsets"] == 272

    cust = client.get("/analytics/customers?datasetId=basketiq_synthetic", headers=AUTH_HEADERS)
    assert cust.status_code == 200
    assert len(cust.json()["clusters"]) == 2
    assert cust.json()["trainingCustomers"] == 954

    temp = client.get("/analytics/temporal?datasetId=basketiq_synthetic", headers=AUTH_HEADERS)
    assert temp.status_code == 200
    assert len(temp.json()["heatmap7x24"]) == 7 * 24
    assert len(temp.json()["topTemporalProducts"]) > 0
    assert len(temp.json()["topTemporalRules"]) > 0

    res_eval = client.get("/analytics/research-evaluation", headers=AUTH_HEADERS)
    assert res_eval.status_code == 200
    assert "preliminaryValidation" in res_eval.json()
    assert "finalHeldOutEvaluation" in res_eval.json()

    ast_eval = client.get("/analytics/assistant-evaluation", headers=AUTH_HEADERS)
    assert ast_eval.status_code == 200
    assert ast_eval.json()["offlineFixtureEvaluation"]["conversations"]["complianceRate"] == 1.0
    assert ast_eval.json()["offlineFixtureEvaluation"]["matching"]["precision"] == 1.0


def test_bvs_simulator_runs_live_without_mutating_frozen_results(client):
    eval_path = PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json"
    before_bytes = eval_path.read_bytes()

    sim = client.post(
        "/analytics/bvs-lab/simulate",
        headers=AUTH_HEADERS,
        json={
            "datasetId": "basketiq_synthetic",
            "basketItems": ["BIQ-001", "BIQ-018"],
            "contextKey": "period:EVENING",
            "weightProfile": "business_oriented",
            "customWeights": {
                "association_strength": 0.25,
                "customer_relevance": 0.20,
                "profitability": 0.30,
                "stability": 0.10,
                "novelty": 0.10,
                "temporal_relevance": 0.05,
            },
            "limit": 5,
        },
    )
    assert sim.status_code == 200
    body = sim.json()
    assert "experimentalIsolationNote" in body
    assert len(body["enhancedRecommendations"]) > 0
    assert "adminBreakdown" in body["enhancedRecommendations"][0]

    assert eval_path.read_bytes() == before_bytes


def test_export_endpoint_prevents_invalid_types_and_returns_safe_csv(client):
    exp = client.get("/analytics/export?type=customer_segments_csv&datasetId=basketiq_synthetic", headers=AUTH_HEADERS)
    assert exp.status_code == 200
    assert "Champions" in exp.text

    bad = client.get("/analytics/export?type=../secret&datasetId=basketiq_synthetic", headers=AUTH_HEADERS)
    assert bad.status_code == 400
