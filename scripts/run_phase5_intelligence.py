"""
BasketIQ Phase 5 Customer Intelligence, RFM, K-Means, Temporal & Coverage Runner.
Operates strictly on Phase 3 TRAINING partitions and saves versioned artifacts under data/artifacts/phase5/.
"""

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

ROOT_DIR = Path(__file__).resolve().parent.parent
AI_DIR = ROOT_DIR / "ai-service"
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from intelligence import (  # noqa: E402
    IntelligenceConfig,
    build_customer_profiles,
    compare_rfm_and_kmeans,
    compute_customer_and_segment_affinities,
    compute_rfm_and_segments,
    compute_temporal_intelligence,
    fit_kmeans_segmentation,
    load_training_intelligence_data,
    save_phase5_artifacts,
    validate_rfm_fixture,
    validate_temporal_fixture,
)
from intelligence.coverage_investigation import run_coverage_investigation  # noqa: E402


def _select_demo_archetypes(
    dataset_id: str,
    profiles_payload: Dict[str, Any],
    rfm_payload: Dict[str, Any],
    clustering_payload: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Select real computed synthetic demonstration profiles (never fabricated)
    illustrating diverse retail shopper archetypes plus explicit cold-start case.
    """
    profiles = profiles_payload.get("profiles", [])
    rfm_map = {r["canonical_customer_id"]: r for r in rfm_payload.get("rfm_records", [])}
    cl_map = {a["canonical_customer_id"]: a for a in clustering_payload.get("assignments", [])}

    archetypes: List[Dict[str, Any]] = []
    if not profiles:
        return archetypes

    def _pack(role: str, prof: Dict[str, Any]):
        cid = prof["canonical_customer_id"]
        rfm_r = rfm_map.get(cid, {})
        cl_r = cl_map.get(cid, {})
        return {
            "archetype_label": role,
            "canonical_customer_id": cid,
            "dataset_id": dataset_id,
            "is_synthetic": True,
            "total_orders": prof["total_orders"],
            "avg_basket_size": prof["avg_basket_size"],
            "total_spend": prof["total_spend"],
            "rfm_segment": rfm_r.get("rfm_segment"),
            "cluster_label": cl_r.get("cluster_label"),
            "preferred_categories": prof["preferred_categories"],
            "preferred_shopping_period": prof["preferred_shopping_period"],
            "top_products": prof["top_products"][:3],
        }

    used_ids = set()

    # 1. Frequent Shopper
    freq_p = max(profiles, key=lambda p: (p["total_orders"], p["total_spend"] or 0.0))
    used_ids.add(freq_p["canonical_customer_id"])
    archetypes.append(_pack("Frequent Grocery Shopper", freq_p))

    # 2. Category-specific (Breakfast/Dairy or Staples) if available
    def _cat_share(p, slug):
        for c in p.get("preferred_categories", []):
            if c["category_slug"] == slug:
                return c["penetration_ratio"]
        return 0.0

    rem = [p for p in profiles if p["canonical_customer_id"] not in used_ids and p["total_orders"] >= 5]
    if rem:
        bk_p = max(rem, key=lambda p: (_cat_share(p, "dairy-breakfast") + _cat_share(p, "bakery-cereals"), p["total_orders"]))
        used_ids.add(bk_p["canonical_customer_id"])
        archetypes.append(_pack("Breakfast & Dairy-Oriented Shopper", bk_p))

    rem = [p for p in profiles if p["canonical_customer_id"] not in used_ids and p["total_orders"] >= 5]
    if rem:
        hh_p = max(rem, key=lambda p: (_cat_share(p, "household-essentials"), p["total_orders"]))
        used_ids.add(hh_p["canonical_customer_id"])
        archetypes.append(_pack("Household Essentials Shopper", hh_p))

    # 4. Occasional Shopper (1-2 orders)
    occ_pool = [p for p in profiles if p["canonical_customer_id"] not in used_ids and p["total_orders"] <= 2]
    if occ_pool:
        occ_p = occ_pool[0]
        used_ids.add(occ_p["canonical_customer_id"])
        archetypes.append(_pack("Occasional Low-Frequency Shopper", occ_p))

    # 5. Explicit Cold-Start Case (No History)
    archetypes.append({
        "archetype_label": "New Customer (No Purchase History / Cold-Start)",
        "canonical_customer_id": f"{dataset_id}:NEW_COLD_START",
        "dataset_id": dataset_id,
        "is_synthetic": True,
        "total_orders": 0,
        "avg_basket_size": None,
        "total_spend": None,
        "rfm_segment": "Insufficient History",
        "cluster_label": None,
        "preferred_categories": [],
        "preferred_shopping_period": None,
        "top_products": [],
    })
    return archetypes


def run_for_dataset(dataset_id: str, include_coverage: bool = False) -> Dict[str, Any]:
    t0 = time.perf_counter()
    cfg = IntelligenceConfig(dataset_id=dataset_id)
    data = load_training_intelligence_data(dataset_id)
    profiles = build_customer_profiles(data, cfg)
    rfm = compute_rfm_and_segments(profiles, cfg)
    clustering = fit_kmeans_segmentation(profiles, data.items_df, cfg)
    comparison = compare_rfm_and_kmeans(rfm, clustering)
    affinities = compute_customer_and_segment_affinities(data, profiles, rfm, clustering, cfg)
    temporal = compute_temporal_intelligence(data, cfg)
    demo_profiles = _select_demo_archetypes(dataset_id, profiles, rfm, clustering)
    coverage = run_coverage_investigation(dataset_id) if include_coverage else None

    dur = time.perf_counter() - t0
    out_dir = save_phase5_artifacts(
        data=data,
        config=cfg,
        profiles_payload=profiles,
        rfm_payload=rfm,
        clustering_payload=clustering,
        rfm_vs_kmeans=comparison,
        affinities_payload=affinities,
        temporal_payload=temporal,
        demo_profiles=demo_profiles,
        coverage_report=coverage,
        duration_sec=dur,
    )

    return {
        "dataset_id": dataset_id,
        "artifact_dir": str(out_dir),
        "duration_sec": round(dur, 4),
        "training_transactions": data.total_training_transactions,
        "training_customers": data.total_training_customers,
        "test_transactions_excluded": data.test_transactions_excluded,
        "rfm_capability": data.rfm_capability,
        "rfm_segments": len(rfm["segment_summary"]),
        "kmeans_selected_k": clustering["selected_k"],
        "kmeans_selection_metrics": clustering["selection_metrics"],
        "reconstruction_parity_passed": clustering["reconstruction_parity_passed"],
        "temporal_rule_contexts_count": temporal["temporal_rule_contexts"]["context_rules_count"],
    }


def main():
    rfm_fx = validate_rfm_fixture()
    temp_fx = validate_temporal_fixture()
    synth = run_for_dataset("basketiq_synthetic", include_coverage=True)
    legacy = run_for_dataset("legacy_instacart", include_coverage=False)
    print(json.dumps({
        "rfm_fixture": rfm_fx,
        "temporal_fixture": temp_fx,
        "basketiq_synthetic": synth,
        "legacy_instacart": legacy,
    }, indent=2))


if __name__ == "__main__":
    main()
