"""
Customer Relevance Feature Foundation & Cold-Start Handling (Phase 5).
Produces bounded [0, 1] candidate relevance features for Phase 6 BVS without performing
final Phase 6 composite BVS recommendation ranking yet.
"""

from typing import Any, Dict, List, Optional


INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION = {
    "product_affinity_weight": 0.40,
    "category_affinity_weight": 0.30,
    "segment_preference_weight": 0.20,
    "recency_signal_weight": 0.10,
    "note": "Initial Phase 5 engineering design assumption only; not empirically tuned Phase 6 BVS weights.",
}


def resolve_cold_start_profile(
    canonical_customer_id: Optional[str],
    profile: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Explicit cold-start classification for new, limited-history, and established shoppers.
    Never invents past orders or claims personalization without supporting history.
    """
    if not canonical_customer_id or profile is None or int(profile.get("total_orders", 0)) <= 0:
        return {
            "canonical_customer_id": canonical_customer_id,
            "history_tier": "NO_HISTORY",
            "total_orders": 0,
            "personalized_evidence_available": False,
            "fallback_strategy": "CURRENT_BASKET_ASSOCIATION_OR_GLOBAL_POPULARITY",
            "explanation": "Based on products in your current basket.",
        }

    total_orders = int(profile.get("total_orders", 0))
    if total_orders < 5:
        return {
            "canonical_customer_id": canonical_customer_id,
            "history_tier": "LIMITED_HISTORY",
            "total_orders": total_orders,
            "personalized_evidence_available": True,
            "fallback_strategy": "BLENDED_LIMITED_AFFINITY_AND_ASSOCIATION_RULES",
            "explanation": f"Based on products in your current basket alongside {total_orders} prior completed order(s).",
        }

    return {
        "canonical_customer_id": canonical_customer_id,
        "history_tier": "ESTABLISHED_HISTORY",
        "total_orders": total_orders,
        "personalized_evidence_available": True,
        "fallback_strategy": "ESTABLISHED_CUSTOMER_AFFINITY_AND_SEGMENT_SIGNALS",
        "explanation": f"Informed by {total_orders} prior completed orders and category affinity patterns.",
    }


def compute_relevance_features(
    candidate_product_ids: List[str],
    canonical_customer_id: Optional[str],
    profile: Optional[Dict[str, Any]],
    rfm_record: Optional[Dict[str, Any]],
    customer_prod_affinities: List[Dict[str, Any]],
    customer_cat_affinities: List[Dict[str, Any]],
    segment_product_penetration: Dict[str, float],
    product_lookup: Dict[str, Dict[str, Any]],
    context_temporal_affinities: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Build normalized [0, 1] customer relevance feature vectors for candidate products
    to supply Phase 6 enhanced MBA scoring cleanly.
    """
    cold_state = resolve_cold_start_profile(canonical_customer_id, profile)
    prod_map = {a["canonical_product_id"]: a for a in (customer_prod_affinities or [])}
    cat_map = {a["category_slug"]: a for a in (customer_cat_affinities or [])}

    # Normalize segment penetration within pool cleanly
    max_seg_pen = max(segment_product_penetration.values()) if segment_product_penetration else 0.0
    t_aff = context_temporal_affinities or {}

    features: List[Dict[str, Any]] = []
    for cpid in candidate_product_ids:
        p_info = product_lookup.get(cpid, {})
        c_slug = p_info.get("category_slug", "uncategorized")

        p_entry = prod_map.get(cpid)
        c_entry = cat_map.get(c_slug)

        prod_freq = min(1.0, max(0.0, float(p_entry["decayed_frequency"]))) if p_entry else 0.0
        cat_pen = min(1.0, max(0.0, float(c_entry["basket_penetration"]))) if c_entry else 0.0
        recency_sig = min(1.0, max(0.0, float(p_entry["recency_decay_weight"]))) if p_entry else (
            min(1.0, max(0.0, (float(rfm_record["r_score"]) / 5.0))) if rfm_record and rfm_record.get("r_score") else 0.0
        )

        raw_seg_pen = float(segment_product_penetration.get(cpid, 0.0))
        seg_norm = min(1.0, raw_seg_pen / max_seg_pen) if max_seg_pen > 0 else 0.0

        # Illustrative linear aggregate ONLY for feature verification; NOT Phase 6 BVS
        if cold_state["history_tier"] == "NO_HISTORY":
            illustrative = round(seg_norm * INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION["segment_preference_weight"], 6)
        else:
            illustrative = round(
                INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION["product_affinity_weight"] * prod_freq
                + INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION["category_affinity_weight"] * cat_pen
                + INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION["segment_preference_weight"] * seg_norm
                + INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION["recency_signal_weight"] * recency_sig,
                6,
            )

        temp_ctx = t_aff.get(cpid)
        features.append({
            "canonical_product_id": cpid,
            "product_name": p_info.get("product_name", cpid),
            "category_slug": c_slug,
            "product_affinity_norm": round(prod_freq, 6),
            "category_affinity_norm": round(cat_pen, 6),
            "segment_preference_norm": round(seg_norm, 6),
            "recency_signal_norm": round(recency_sig, 6),
            "prior_product_orders": int(p_entry["order_count"]) if p_entry else 0,
            "prior_category_orders": int(c_entry["order_count"]) if c_entry else 0,
            "illustrative_relevance_assumption": min(1.0, max(0.0, illustrative)),
            "temporal_context_affinity_ratio": temp_ctx.get("temporal_affinity_ratio") if temp_ctx else None,
            "temporal_evidence_sufficient": temp_ctx.get("evidence_sufficient") if temp_ctx else False,
        })

    return {
        "cold_start_state": cold_state,
        "weights_assumption": INITIAL_RELEVANCE_WEIGHTS_ASSUMPTION,
        "rfm_segment": rfm_record.get("rfm_segment") if rfm_record else None,
        "features": features,
    }
