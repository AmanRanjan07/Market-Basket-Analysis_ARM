"""
Phase 14.2 Acceptance Tests — Interactive Market Basket Analysis Research Lab (Stages A-G).
"""

import json
import math
import shutil
from pathlib import Path

import pytest

import research_lab as rl


@pytest.fixture(autouse=True)
def _cleanup_test_sessions():
    created_ids = []
    orig_create = rl.create_session_from_dataset

    def _wrapped(*args, **kwargs):
        res = orig_create(*args, **kwargs)
        created_ids.append(res["session_id"])
        return res

    rl.create_session_from_dataset = _wrapped
    try:
        yield
    finally:
        rl.create_session_from_dataset = orig_create
        for sid in created_ids:
            sdir = rl.EXPLORATORY_ROOT / sid
            if sdir.exists():
                shutil.rmtree(sdir, ignore_errors=True)


def test_classroom_demo_end_to_end_stages_a_through_g():
    # Stage A + B
    sess = rl.create_session_from_dataset("classroom_demo")
    sid = sess["session_id"]
    prep = sess["preprocessing"]
    assert prep["before_after"]["raw_rows"] == 30
    assert prep["anomaly_counts"]["duplicate_rows_or_order_items"] >= 1
    assert prep["anomaly_counts"]["cancelled_or_excluded_status"] == 1
    assert prep["anomaly_counts"]["invalid_quantity"] == 1
    assert prep["before_after"]["cleaned_rows"] == 27

    # Stage C EDA
    eda = rl.compute_session_eda(sid)
    assert eda["available"] is True
    assert eda["customer_behavior"]["available"] is True
    assert eda["temporal_patterns"]["available"] is True
    assert eda["revenue_profitability"]["available"] is True
    assert eda["revenue_profitability"]["margin_available"] is True

    # Stage D Mining (FP-Growth + ECLAT parity)
    mine = rl.run_session_mining(sid, algorithm="both", min_support=0.15, min_confidence=0.40, min_lift=1.0)
    assert mine["available"] is True
    assert mine["parity"]["itemset_exact_match"] is True
    assert mine["parity"]["rule_exact_match"] is True
    assert mine["rule_count"] > 0

    # Threshold recomputation: raising min_support reduces rule count
    mine_strict = rl.run_session_mining(sid, algorithm="fp_growth", min_support=0.45, min_confidence=0.80, min_lift=1.0)
    assert mine_strict["rule_count"] <= mine["rule_count"]

    # Stage E Intelligence
    intel = rl.compute_session_intelligence(sid)
    assert intel["customer_intelligence"]["available"] is True
    assert intel["temporal_intelligence"]["available"] is True
    first_cust = intel["customer_intelligence"]["customers"][0]["customer_id"]

    # Re-run default mining so Stage F has full rule set
    rl.run_session_mining(sid, algorithm="fp_growth", min_support=0.15, min_confidence=0.40, min_lift=1.0)

    # Stage F Recommendation Generation
    rec = rl.generate_session_recommendations(
        sid, basket_items=["BIQ-001"], customer_id=first_cust, time_period="EVENING", weight_profile="balanced"
    )
    assert rec["available"] is True
    assert len(rec["recommendations"]) > 0
    top = rec["recommendations"][0]
    assert top["bvs_100"] is not None
    assert top["components"]["association_strength"] is not None

    # Stage G Exports
    for exp_type in ("cleaned_csv", "preprocessing_json", "itemsets_csv", "rules_csv", "recommendations_json", "manifest_json"):
        payload, media_type, fname = rl.build_export_payload(sid, exp_type)
        assert len(payload) > 0
        assert sid in fname
        if exp_type == "manifest_json":
            manifest = json.loads(payload.decode("utf-8"))
            assert manifest["dataset_sha256"] == sess["dataset_sha256"]
            assert manifest["isolation_policy"] == "EXPLORATORY_ISOLATED_FROM_FROZEN_AND_OPERATIONAL"


def test_hand_calculated_fixture_exact_support_confidence_lift_and_no_synthetic_imputation():
    """
    4 clean baskets + 1 cancelled + 1 overlapping invalid row:
      T1: {A, B}
      T2: {A, B}
      T3: {A, C}
      T4: {B}
    For A -> B:
      support(A) = 3/4 = 0.75
      support(B) = 3/4 = 0.75
      support(A,B) = 2/4 = 0.50
      confidence(A -> B) = 2/3 = 0.666667
      lift(A -> B) = (2/4) / ((3/4)*(3/4)) = 0.50 / 0.5625 = 0.888889
    Also verifies zero synthetic customer/timestamp/price invention when only order_id & item_code exist.
    """
    csv_text = (
        "order_id,item_code,qty,status\n"
        "T1,A,1,COMPLETED\n"
        "T1,B,1,COMPLETED\n"
        "T2,A,1,COMPLETED\n"
        "T2,B,1,COMPLETED\n"
        "T3,A,1,COMPLETED\n"
        "T3,C,1,COMPLETED\n"
        "T4,B,1,COMPLETED\n"
        "T5,A,-3,CANCELLED\n"  # Overlapping anomaly: both CANCELLED and invalid qty
    ).encode("utf-8")

    insp = rl.inspect_csv_upload(csv_text, "fixture.csv")
    assert insp["row_count"] == 8

    sess = rl.create_session_from_dataset(
        "upload_csv",
        csv_bytes=csv_text,
        filename="fixture.csv",
        column_mapping={"transaction_id": "order_id", "product_id": "item_code", "quantity": "qty", "status": "status"},
    )
    sid = sess["session_id"]
    prep = sess["preprocessing"]
    assert prep["uniquely_removed_rows"] == 1
    assert prep["overlapping_anomaly_rows"] == 1
    assert prep["attribute_availability"]["has_customer_id"] is False
    assert prep["attribute_availability"]["has_timestamps"] is False
    assert prep["attribute_availability"]["has_unit_price"] is False

    mine = rl.run_session_mining(sid, algorithm="both", min_support=0.25, min_confidence=0.50, min_lift=0.50)
    assert mine["parity"]["itemset_exact_match"] is True
    assert mine["parity"]["rule_exact_match"] is True

    rule_ab = [r for r in mine["rules"] if r["antecedent"] == ["A"] and r["consequent"] == ["B"]]
    assert len(rule_ab) == 1
    assert math.isclose(rule_ab[0]["support"], 0.50, abs_tol=1e-5)
    assert math.isclose(rule_ab[0]["confidence"], 2.0 / 3.0, abs_tol=1e-5)
    assert math.isclose(rule_ab[0]["lift"], 8.0 / 9.0, abs_tol=1e-5)


def test_error_bounds_empty_oversized_norules_and_traversal():
    with pytest.raises(ValueError, match="empty"):
        rl.inspect_csv_upload(b"", "empty.csv")

    with pytest.raises(ValueError, match="exceeds"):
        rl.inspect_csv_upload(b"a,b\n" + b"1,2\n" * 1_500_000, "huge.csv")

    with pytest.raises(ValueError, match="Invalid session_id"):
        rl.compute_session_eda("../phase9")

    # No-rule threshold case returns cleanly with rule_count == 0
    sess = rl.create_session_from_dataset("classroom_demo")
    mine = rl.run_session_mining(sess["session_id"], algorithm="fp_growth", min_support=0.99, min_confidence=0.99, min_lift=5.0)
    assert mine["rule_count"] == 0
    assert mine["message"] is not None
