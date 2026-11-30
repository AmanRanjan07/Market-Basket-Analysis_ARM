"""
Association Strength Component (A) for Phase 6 Enhanced MBA.
Normalizes training support (log-min-max) and positive lift (capped log-lift where lift <= 1 -> 0)
cleanly into [0, 1] while preserving exact raw FP-Growth/ECLAT metrics and evidence counts.
"""

import math
from typing import Any, Dict, List, Optional

from .config import EnhancedMBAConfig
from .normalization import apply_minmax, clip01, ensure_finite, fit_minmax_params


def fit_association_strength_params(rules: List[Dict[str, Any]]) -> Dict[str, Any]:
    supports = [float(r["support"]) for r in rules if r.get("support") is not None]
    pos_excess_lifts = [max(0.0, float(r["lift"]) - 1.0) for r in rules if r.get("lift") is not None]
    supp_params = fit_minmax_params(supports, use_log1p=True)
    lift_cap = float(np.percentile(pos_excess_lifts, 95)) if False else None
    import numpy as np
    if pos_excess_lifts:
        cap_excess = max(1.0, float(np.percentile(pos_excess_lifts, 95)))
    else:
        cap_excess = 5.0
    return {
        "support_log_minmax": supp_params,
        "lift_excess_p95_cap": round(cap_excess, 8),
        "lift_zero_floor": 1.0,
    }


def compute_association_strength(
    rule: Optional[Dict[str, Any]],
    norm_params: Dict[str, Any],
    config: EnhancedMBAConfig,
) -> Dict[str, Any]:
    """
    A = alpha * norm_support + beta * confidence + gamma * norm_positive_lift.
    Returns unavailable state if rule is missing; lift <= 1 produces lift_score = 0.0 cleanly.
    """
    if not rule or rule.get("support") is None or rule.get("confidence") is None or rule.get("lift") is None:
        return {
            "available": False,
            "score": None,
            "reason": "NO_ASSOCIATION_RULE",
        }

    supp = ensure_finite(rule["support"], "support")
    conf = clip01(ensure_finite(rule["confidence"], "confidence"))
    lift = ensure_finite(rule["lift"], "lift")

    norm_supp = apply_minmax(supp, norm_params["support_log_minmax"], constant_default=0.5)
    assert norm_supp is not None

    # Lift <= 1 indicates independence or negative association -> 0.0 positive lift score
    if lift <= 1.0:
        norm_lift = 0.0
    else:
        cap_ex = max(1e-6, float(norm_params.get("lift_excess_p95_cap", 5.0)))
        norm_lift = clip01(math.log1p(lift - 1.0) / math.log1p(cap_ex))

    alpha = float(config.assoc_alpha_support)
    beta = float(config.assoc_beta_confidence)
    gamma = float(config.assoc_gamma_lift)
    w_sum = alpha + beta + gamma
    raw_score = (alpha * norm_supp + beta * conf + gamma * norm_lift) / w_sum

    return {
        "available": True,
        "score": clip01(raw_score),
        "raw_support": supp,
        "raw_confidence": conf,
        "raw_lift": lift,
        "raw_leverage": rule.get("leverage"),
        "raw_conviction": rule.get("conviction"),
        "conviction_is_infinite": bool(rule.get("conviction_is_infinite", False)),
        "joint_support_count": int(rule.get("combined_support_count", 0)),
        "antecedent_support_count": int(rule.get("antecedent_support_count", 0)),
        "consequent_support_count": int(rule.get("consequent_support_count", 0)),
        "subscores": {
            "normalized_support": round(norm_supp, 6),
            "confidence": round(conf, 6),
            "normalized_positive_lift": round(norm_lift, 6),
        },
    }
