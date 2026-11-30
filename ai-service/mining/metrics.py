"""
Mathematically Exact Association-Rule Metric Calculations.
Handles zero denominators and infinite conviction without producing IEEE NaN / Infinity in JSON.
"""

import math
from typing import Any, Dict, Optional


def is_valid_finite_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def compute_rule_metrics(
    total_transactions: int,
    antecedent_count: int,
    consequent_count: int,
    combined_count: int,
) -> Dict[str, Any]:
    """
    Compute exact MBA rule metrics from integer transaction counts:
      - support(A -> B) = count(A U B) / N
      - confidence(A -> B) = count(A U B) / count(A)
      - lift(A -> B) = confidence(A -> B) / support(B) = support(A U B) / (support(A) * support(B))
      - leverage(A -> B) = support(A U B) - support(A) * support(B)
      - conviction(A -> B) = (1 - support(B)) / (1 - confidence(A -> B))  (None + infinite flag if confidence == 1)
    """
    if total_transactions <= 0:
        raise ValueError("total_transactions N must be positive")
    if antecedent_count < 0 or consequent_count < 0 or combined_count < 0:
        raise ValueError("Transaction counts cannot be negative")
    if combined_count > antecedent_count or combined_count > consequent_count:
        raise ValueError(
            f"Combined count ({combined_count}) cannot exceed antecedent ({antecedent_count}) or consequent ({consequent_count})"
        )

    n = float(total_transactions)
    supp_a = antecedent_count / n
    supp_b = consequent_count / n
    supp_ab = combined_count / n

    confidence: Optional[float]
    if antecedent_count == 0:
        confidence = None
    else:
        confidence = combined_count / float(antecedent_count)

    lift: Optional[float]
    if confidence is None or consequent_count == 0 or supp_b <= 0.0:
        lift = None
    else:
        lift = confidence / supp_b

    leverage: Optional[float]
    if antecedent_count == 0 or consequent_count == 0:
        leverage = None
    else:
        leverage = supp_ab - (supp_a * supp_b)

    conviction: Optional[float]
    conviction_is_infinite = False
    if confidence is None:
        conviction = None
    elif confidence >= 1.0 - 1e-15 or abs(1.0 - confidence) <= 1e-15:
        conviction = None
        conviction_is_infinite = True
    else:
        conv_val = (1.0 - supp_b) / (1.0 - confidence)
        if not math.isfinite(conv_val):
            conviction = None
            conviction_is_infinite = True
        else:
            conviction = conv_val

    return {
        "total_transactions": int(total_transactions),
        "antecedent_support_count": int(antecedent_count),
        "consequent_support_count": int(consequent_count),
        "combined_support_count": int(combined_count),
        "antecedent_support": supp_a,
        "consequent_support": supp_b,
        "support": supp_ab,
        "confidence": confidence,
        "lift": lift,
        "leverage": leverage,
        "conviction": conviction,
        "conviction_is_infinite": conviction_is_infinite,
    }
