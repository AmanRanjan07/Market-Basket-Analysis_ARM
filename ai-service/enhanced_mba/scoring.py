"""
Composite Business Value Score (BVS) Engine with Evidence-Aware Missing-Component Policy (Phase 6).
Strictly validates weight configurations, distinguishes missing vs genuine zero scores,
renormalizes weights over available components, and reconciles exact contributions to final BVS.
"""

import math
from typing import Any, Dict, List, Optional

from .config import COMPONENT_KEYS, BVSWeightProfile
from .normalization import clip01, ensure_finite


def validate_bvs_weights(weights: Dict[str, float]) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for key in COMPONENT_KEYS:
        if key not in weights:
            raise ValueError(f"Missing BVS weight '{key}'")
        val = ensure_finite(weights[key], f"weight[{key}]")
        if val < 0.0:
            raise ValueError(f"Negative weight not permitted for '{key}': {val}")
        out[key] = val
    total = sum(out.values())
    if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-6):
        raise ValueError(f"Configured BVS weights must sum to 1.0 (got {total:.8f})")
    return out


def compute_composite_bvs(
    component_scores: Dict[str, Optional[float]],
    weight_profile: BVSWeightProfile,
    require_association_strength: bool = True,
) -> Dict[str, Any]:
    """
    Combine available [0, 1] components:
      effective_weight[i] = configured_weight[i] / sum(configured_weight[j] for available j)
      BVS = sum(effective_weight[i] * score[i] for available i)
    Returns exact unrounded floats internally alongside bvs_score_100 = round(BVS * 100, 2).
    Missing components receive contribution=None (never silently converted to genuine zero).
    """
    configured = validate_bvs_weights(weight_profile.as_dict())

    if require_association_strength and component_scores.get("association_strength") is None:
        return {
            "valid": False,
            "bvs": None,
            "bvs_100": None,
            "reason": "MANDATORY_ASSOCIATION_STRENGTH_UNAVAILABLE",
            "configured_weights": configured,
            "effective_weights": {k: 0.0 for k in COMPONENT_KEYS},
            "available_components": [],
            "unavailable_components": list(COMPONENT_KEYS),
            "evidence_coverage": 0.0,
            "contributions": {k: None for k in COMPONENT_KEYS},
        }

    available_keys: List[str] = []
    unavailable_keys: List[str] = []
    validated_scores: Dict[str, Optional[float]] = {}

    for key in COMPONENT_KEYS:
        raw = component_scores.get(key)
        if raw is None:
            unavailable_keys.append(key)
            validated_scores[key] = None
        else:
            s_val = clip01(ensure_finite(raw, f"component[{key}]"))
            available_keys.append(key)
            validated_scores[key] = s_val

    avail_weight_sum = sum(configured[k] for k in available_keys)
    if not available_keys or avail_weight_sum <= 1e-12:
        return {
            "valid": False,
            "bvs": None,
            "bvs_100": None,
            "reason": "NO_WEIGHTED_COMPONENTS_AVAILABLE",
            "configured_weights": configured,
            "effective_weights": {k: 0.0 for k in COMPONENT_KEYS},
            "available_components": available_keys,
            "unavailable_components": unavailable_keys,
            "evidence_coverage": 0.0,
            "contributions": {k: None for k in COMPONENT_KEYS},
        }

    effective_weights: Dict[str, float] = {}
    contributions: Dict[str, Optional[float]] = {}
    bvs_total = 0.0

    for key in COMPONENT_KEYS:
        if validated_scores[key] is None:
            effective_weights[key] = 0.0
            contributions[key] = None
        else:
            eff_w = configured[key] / avail_weight_sum
            contrib = eff_w * float(validated_scores[key])
            effective_weights[key] = eff_w
            contributions[key] = contrib
            bvs_total += contrib

    bvs_clamped = clip01(bvs_total)
    return {
        "valid": True,
        "weight_profile": weight_profile.name,
        "weight_config_hash": weight_profile.config_hash(),
        "bvs": bvs_clamped,
        "bvs_100": round(bvs_clamped * 100.0, 2),
        "configured_weights": configured,
        "effective_weights": effective_weights,
        "component_scores": validated_scores,
        "contributions": contributions,
        "available_components": available_keys,
        "unavailable_components": unavailable_keys,
        "evidence_coverage": round(avail_weight_sum, 6),
        "renormalized": len(unavailable_keys) > 0 and avail_weight_sum < 1.0 - 1e-9,
    }
