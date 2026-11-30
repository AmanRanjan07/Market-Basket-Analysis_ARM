"""Phase 12 Acceptance Tests: Live Dynamic Customer Intelligence & Operational Model Lifecycle."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "ai-service"))

from enhanced_mba.service import EnhancedMBAService
from operational_lifecycle import OperationalModelManager


def test_two_live_customers_receive_differentiated_bvs_rankings():
    svc = EnhancedMBAService()
    # Cold start: both users receive identical NO_HISTORY rankings
    cold_a = svc.recommend(
        dataset_id="basketiq_synthetic",
        basket_items=["BIQ-001"],
        customer_id="app_user:901",
        context_key="period:EVENING",
        mode="enhanced_mba",
        limit=4,
    )
    cold_b = svc.recommend(
        dataset_id="basketiq_synthetic",
        basket_items=["BIQ-001"],
        customer_id="app_user:902",
        context_key="period:EVENING",
        mode="enhanced_mba",
        limit=4,
    )
    assert cold_a["historyTier"] == "NO_HISTORY"
    assert cold_b["historyTier"] == "NO_HISTORY"
    assert [r["sku"] for r in cold_a["recommendations"]] == [r["sku"] for r in cold_b["recommendations"]]

    # Customer A: 3 orders of Cooking Ghee (BIQ-095) -> LIMITED_HISTORY
    hist_a = {
        "canonicalCustomerId": "app_user:901",
        "eligibleOrdersCount": 3,
        "totalSpend": 1047.0,
        "daysSinceLastOrder": 2.0,
        "productHistory": [
            {"sku": "BIQ-095", "canonicalProductId": "basketiq:BIQ-095", "categorySlug": "cooking-oils-spices", "orderCount": 3, "daysSinceLastPurchase": 2.0}
        ],
        "categoryHistory": [{"categorySlug": "cooking-oils-spices", "orderCount": 3}],
    }
    # Customer B: 6 orders of Active Clean Detergent (BIQ-126) -> ESTABLISHED_HISTORY
    hist_b = {
        "canonicalCustomerId": "app_user:902",
        "eligibleOrdersCount": 6,
        "totalSpend": 1260.0,
        "daysSinceLastOrder": 1.0,
        "productHistory": [
            {"sku": "BIQ-126", "canonicalProductId": "basketiq:BIQ-126", "categorySlug": "household-essentials", "orderCount": 6, "daysSinceLastPurchase": 1.0}
        ],
        "categoryHistory": [{"categorySlug": "household-essentials", "orderCount": 6}],
    }

    rec_a = svc.recommend(
        dataset_id="basketiq_synthetic",
        basket_items=["BIQ-001"],
        customer_id="app_user:901",
        context_key="period:EVENING",
        mode="enhanced_mba",
        limit=4,
        live_customer_history=hist_a,
    )
    rec_b = svc.recommend(
        dataset_id="basketiq_synthetic",
        basket_items=["BIQ-001"],
        customer_id="app_user:902",
        context_key="period:EVENING",
        mode="enhanced_mba",
        limit=4,
        live_customer_history=hist_b,
    )

    assert rec_a["historyTier"] == "LIMITED_HISTORY"
    assert rec_b["historyTier"] == "ESTABLISHED_HISTORY"

    top_a = rec_a["recommendations"][0]["sku"]
    top_b = rec_b["recommendations"][0]["sku"]
    assert top_a != top_b, f"Expected differentiated top recommendation for distinct live histories, got {top_a} vs {top_b}"
    assert top_a == "BIQ-095"
    assert top_b in {"BIQ-126", "BIQ-127"}
    assert rec_a["recommendations"][0]["explanationTags"] != rec_b["recommendations"][0]["explanationTags"] or top_a != top_b


def test_operational_model_refresh_and_rollback_isolated(tmp_path: Path):
    mgr = OperationalModelManager(base_dir=tmp_path / "operational", min_transactions=5)

    # 1. Insufficient volume guard (does not fabricate rules)
    insuff = mgr.refresh(raw_orders=[
        {"canonicalTransactionId": "ORD-1", "canonicalCustomerId": "app_user:1", "orderStatus": "CONFIRMED", "totalAmount": 100.0, "items": [{"sku": "BIQ-001", "quantity": 1}]}
    ])
    assert insuff["refreshed"] is False
    assert insuff["status"] == "INSUFFICIENT_VOLUME"

    # 2. Sufficient valid orders + cancelled/duplicate filtering
    orders = []
    for i in range(1, 7):
        orders.append({
            "canonicalTransactionId": f"ORD-OK-{i}",
            "canonicalCustomerId": f"app_user:{(i % 2) + 1}",
            "orderStatus": "CONFIRMED",
            "totalAmount": 498.0,
            "createdAt": "2026-11-27T18:30:00+05:30",
            "items": [{"sku": "BIQ-001", "quantity": 1}, {"sku": "BIQ-095", "quantity": 1}],
        })
    # Duplicate + Cancelled must be excluded
    orders.append(orders[0])
    orders.append({
        "canonicalTransactionId": "ORD-CANCELLED",
        "canonicalCustomerId": "app_user:1",
        "orderStatus": "CANCELLED",
        "totalAmount": 999.0,
        "items": [{"sku": "BIQ-126", "quantity": 1}],
    })

    v1 = mgr.refresh(raw_orders=orders, min_support=0.3, min_confidence=0.5)
    assert v1["refreshed"] is True
    assert v1["status"] == "SUCCESS"
    v1_id = v1["activeVersion"]
    assert v1["activeMetadata"]["eligibleTransactionCount"] == 6
    assert v1["activeMetadata"]["excludedCount"] == 1
    assert v1["activeMetadata"]["duplicateCount"] == 1
    assert v1["activeMetadata"]["fpRuleCount"] == v1["activeMetadata"]["eclatRuleCount"] > 0

    # 3. Second refresh + rollback to v1
    v2 = mgr.refresh(raw_orders=orders, min_support=0.3, min_confidence=0.5)
    assert v2["refreshed"] is True
    assert v2["previousVersion"] == v1_id

    rb = mgr.rollback()
    assert rb["rolledBack"] is True
    assert rb["activeVersion"] == v1_id


def test_recommendation_engine_consumes_active_operational_model_and_rollback(tmp_path: Path):
    mgr = OperationalModelManager(base_dir=tmp_path / "op_exec", min_transactions=5)
    svc = EnhancedMBAService(operational_manager=mgr)

    # 1. Before any operational model exists, fallback baseline is used
    base_res = svc.recommend(dataset_id="basketiq_synthetic", basket_items=["BIQ-001"], limit=3)
    assert base_res["operationalModelVersion"] is None
    assert "frozen research baseline" in base_res["operationalSourceProvenance"]

    # 2. Activate v1: BIQ-001 -> BIQ-176 (Apples)
    orders_v1 = [
        {"canonicalTransactionId": f"V1-{i}", "canonicalCustomerId": "app_user:1", "orderStatus": "CONFIRMED", "totalAmount": 299.0, "items": [{"sku": "BIQ-001", "quantity": 1}, {"sku": "BIQ-176", "quantity": 1}]}
        for i in range(6)
    ]
    r1 = mgr.refresh(raw_orders=orders_v1, min_support=0.3, min_confidence=0.5)
    assert r1["refreshed"] is True
    v1_id = r1["activeVersion"]

    rec_v1 = svc.recommend(dataset_id="basketiq_synthetic", basket_items=["BIQ-001"], limit=3)
    assert rec_v1["operationalModelVersion"] == v1_id
    assert rec_v1["operationalSourceProvenance"] == "LIVE_APPLICATION_ORDERS"
    assert rec_v1["operationalFallbackUsed"] is False
    assert rec_v1["recommendations"][0]["sku"] == "BIQ-176"

    # 3. Activate v2: BIQ-001 -> BIQ-166 (Cornflakes)
    orders_v2 = [
        {"canonicalTransactionId": f"V2-{i}", "canonicalCustomerId": "app_user:2", "orderStatus": "CONFIRMED", "totalAmount": 349.0, "items": [{"sku": "BIQ-001", "quantity": 1}, {"sku": "BIQ-166", "quantity": 1}]}
        for i in range(6)
    ]
    r2 = mgr.refresh(raw_orders=orders_v2, min_support=0.3, min_confidence=0.5)
    v2_id = r2["activeVersion"]
    rec_v2 = svc.recommend(dataset_id="basketiq_synthetic", basket_items=["BIQ-001"], limit=3)
    assert rec_v2["operationalModelVersion"] == v2_id
    assert rec_v2["recommendations"][0]["sku"] == "BIQ-166"

    # 4. Insufficient volume refresh preserves v2
    fail_r = mgr.refresh(raw_orders=[orders_v1[0]])
    assert fail_r["refreshed"] is False
    assert mgr.get_status()["activeVersion"] == v2_id

    # 5. Rollback restores v1 and recommendations immediately switch back to BIQ-176
    rb = mgr.rollback()
    assert rb["activeVersion"] == v1_id
    rec_rb = svc.recommend(dataset_id="basketiq_synthetic", basket_items=["BIQ-001"], limit=3)
    assert rec_rb["operationalModelVersion"] == v1_id
    assert rec_rb["recommendations"][0]["sku"] == "BIQ-176"
