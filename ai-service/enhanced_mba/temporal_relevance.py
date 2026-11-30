"""
Temporal Relevance Component (T) for Phase 6 Enhanced MBA.
Reuses Phase 5 temporal product affinity ratios (context_prob / global_prob)
and context-specific rule metrics without assuming ratio > 1 is a probability.
"""

from typing import Any, Dict, Optional

from .normalization import clip01


def _ratio_to_bounded_score(ratio: float) -> float:
    """
    Bounded monotonic transform f(r) = r / (r + 1) in [0, 1):
      r = 0.0 -> 0.00
      r = 1.0 (no contextual elevation vs global) -> 0.50
      r = 3.0 -> 0.75
      r = 4.0 -> 0.80
    Curbs extreme spikes while keeping neutral independence exactly at 0.50.
    """
    r = max(0.0, float(ratio))
    return clip01(r / (r + 1.0))


def compute_temporal_relevance_score(
    canonical_product_id: str,
    rule_id: Optional[str],
    context_key: Optional[str],
    temporal_product_entries: Dict[str, Dict[str, Any]],
    temporal_rule_entries: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Compute bounded T in [0, 1] for an active context (e.g. 'period:MORNING').
    Returns available=False cleanly if context is unspecified or evidence is insufficient.
    """
    if not context_key:
        return {
            "available": False,
            "score": None,
            "context_key": None,
            "reason": "NO_ACTIVE_TEMPORAL_CONTEXT",
        }

    prod_entry = temporal_product_entries.get(f"{context_key}::{canonical_product_id}")
    rule_entry = temporal_rule_entries.get(f"{context_key}::{rule_id}") if rule_id else None

    prod_ok = bool(prod_entry and prod_entry.get("evidence_sufficient") and prod_entry.get("temporal_affinity_ratio") is not None)
    rule_ok = bool(rule_entry and rule_entry.get("evidence_sufficient") and rule_entry.get("context_lift") is not None)

    if not prod_ok and not rule_ok:
        return {
            "available": False,
            "score": None,
            "context_key": context_key,
            "reason": "INSUFFICIENT_CONTEXTUAL_EVIDENCE",
        }

    if prod_ok and rule_ok:
        p_score = _ratio_to_bounded_score(float(prod_entry["temporal_affinity_ratio"]))
        r_score = _ratio_to_bounded_score(float(rule_entry["context_lift"]))
        score = clip01(0.70 * p_score + 0.30 * r_score)
        return {
            "available": True,
            "score": score,
            "context_key": context_key,
            "product_affinity_ratio": prod_entry["temporal_affinity_ratio"],
            "context_rule_lift": rule_entry["context_lift"],
            "context_rule_confidence": rule_entry["context_confidence"],
            "mode": "PRODUCT_PLUS_CONTEXT_RULE",
        }

    if prod_ok:
        p_score = _ratio_to_bounded_score(float(prod_entry["temporal_affinity_ratio"]))
        return {
            "available": True,
            "score": p_score,
            "context_key": context_key,
            "product_affinity_ratio": prod_entry["temporal_affinity_ratio"],
            "context_rule_lift": None,
            "context_rule_confidence": None,
            "mode": "PRODUCT_CONTEXT_AFFINITY_ONLY",
        }

    r_score = _ratio_to_bounded_score(float(rule_entry["context_lift"]))
    return {
        "available": True,
        "score": r_score,
        "context_key": context_key,
        "product_affinity_ratio": None,
        "context_rule_lift": rule_entry["context_lift"],
        "context_rule_confidence": rule_entry["context_confidence"],
        "mode": "CONTEXT_RULE_LIFT_ONLY",
    }
