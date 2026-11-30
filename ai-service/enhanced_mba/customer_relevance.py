"""
Customer Relevance Component (R) for Phase 6 Enhanced MBA.
Reuses Phase 5 non-redundant product/category/segment affinity + customer recency
with Bayesian history shrinkage for limited-history users and explicit unavailability
for cold-start / anonymous users (never inventing preferences or penalizing unpurchased items).
"""

from typing import Any, Dict, Optional

from .config import EnhancedMBAConfig
from .normalization import clip01


def compute_customer_relevance(
    canonical_product_id: str,
    category_slug: Optional[str],
    canonical_customer_id: Optional[str],
    customer_profile: Optional[Dict[str, Any]],
    rfm_record: Optional[Dict[str, Any]],
    prod_affinity_entry: Optional[Dict[str, Any]],
    cat_affinity_entry: Optional[Dict[str, Any]],
    segment_penetration: float,
    max_segment_penetration: float,
    config: EnhancedMBAConfig,
) -> Dict[str, Any]:
    """
    Compute R in [0, 1] strictly from eligible prior history:
      - NO_HISTORY / anonymous -> available = False (weight cleanly renormalized by BVS).
      - LIMITED_HISTORY (1..4 orders) -> shrinks personal affinities by shrinkage = n / (n + k) toward segment baseline.
      - ESTABLISHED_HISTORY (>= 5 orders) -> uses un-decayed raw product freq (eliminates double-counting with standalone recency_signal),
        distinct-order category penetration, normalized segment preference, and standalone recency signal.
    """
    if not canonical_customer_id or not customer_profile or int(customer_profile.get("total_orders", 0)) <= 0:
        return {
            "available": False,
            "score": None,
            "history_tier": "NO_HISTORY",
            "reason": "COLD_START_OR_ANONYMOUS",
            "matched_previous_product": False,
            "matched_preferred_category": False,
        }

    total_orders = int(customer_profile["total_orders"])
    # Raw order frequency avoids double-counting recency decay inside standalone recency_signal
    raw_prod_freq = clip01(float(prod_affinity_entry["customer_order_frequency"])) if prod_affinity_entry else 0.0
    raw_cat_pen = clip01(float(cat_affinity_entry["basket_penetration"])) if cat_affinity_entry else 0.0
    seg_norm = clip01(segment_penetration / max_segment_penetration) if max_segment_penetration > 0 else 0.0

    # Recency signal: use item-level recency decay if bought before, else category/customer RFM recency score proxy
    if prod_affinity_entry and prod_affinity_entry.get("recency_decay_weight") is not None:
        rec_sig = clip01(float(prod_affinity_entry["recency_decay_weight"]))
    elif rfm_record and rfm_record.get("r_score") is not None:
        rec_sig = clip01(float(rfm_record["r_score"]) / 5.0)
    else:
        rec_sig = 0.0

    shrinkage = total_orders / float(total_orders + config.limited_history_shrinkage_k)
    tier = "ESTABLISHED_HISTORY" if total_orders >= 5 else "LIMITED_HISTORY"

    if tier == "LIMITED_HISTORY":
        eff_prod = shrinkage * raw_prod_freq + (1.0 - shrinkage) * seg_norm
        eff_cat = shrinkage * raw_cat_pen + (1.0 - shrinkage) * seg_norm
    else:
        eff_prod = raw_prod_freq
        eff_cat = raw_cat_pen

    score = (
        config.rel_w_product * eff_prod
        + config.rel_w_category * eff_cat
        + config.rel_w_segment * seg_norm
        + config.rel_w_recency * rec_sig
    )

    return {
        "available": True,
        "score": clip01(score),
        "history_tier": tier,
        "total_orders": total_orders,
        "shrinkage_factor": round(shrinkage, 4),
        "matched_previous_product": bool(prod_affinity_entry and prod_affinity_entry.get("order_count", 0) > 0),
        "matched_preferred_category": bool(cat_affinity_entry and cat_affinity_entry.get("basket_penetration", 0) >= 0.20),
        "subscores": {
            "product_affinity": round(eff_prod, 6),
            "category_affinity": round(eff_cat, 6),
            "segment_preference": round(seg_norm, 6),
            "recency_signal": round(rec_sig, 6),
        },
    }
