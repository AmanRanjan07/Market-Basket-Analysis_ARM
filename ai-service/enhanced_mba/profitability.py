"""
Estimated Product Profitability Component (P) for Phase 6 Enhanced MBA.
Preserves SYNTHETIC_DEMO / ACTUAL / UNAVAILABLE cost provenance and strictly isolates
cost/margin values from public customer-facing API outputs.
"""

from typing import Any, Dict, List, Optional

from .config import EnhancedMBAConfig
from .normalization import apply_minmax, clip01, fit_minmax_params


def compute_product_margin_metrics(
    selling_price: Optional[float],
    cost_price: Optional[float],
    cost_price_source: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Exact unit gross profit and gross margin calculations:
      unit_gross_profit = selling_price - cost_price
      gross_margin_ratio = (selling_price - cost_price) / selling_price
    Distinguishes gross margin from realized net profit; handles zero/negative/missing inputs cleanly.
    """
    if selling_price is None or selling_price <= 0:
        return {
            "available": False,
            "selling_price": selling_price,
            "cost_price": cost_price,
            "cost_price_source": cost_price_source or "UNAVAILABLE",
            "estimated_unit_gross_profit": None,
            "estimated_gross_margin_ratio": None,
            "estimated_gross_margin_pct": None,
            "reason": "INVALID_OR_ZERO_SELLING_PRICE",
        }
    if cost_price is None:
        return {
            "available": False,
            "selling_price": round(float(selling_price), 2),
            "cost_price": None,
            "cost_price_source": cost_price_source or "UNAVAILABLE",
            "estimated_unit_gross_profit": None,
            "estimated_gross_margin_ratio": None,
            "estimated_gross_margin_pct": None,
            "reason": "MISSING_COST_PRICE",
        }
    sp = float(selling_price)
    cp = float(cost_price)
    if cp < 0:
        raise ValueError(f"cost_price cannot be negative (got {cp})")

    unit_profit = sp - cp
    margin_ratio = unit_profit / sp
    return {
        "available": True,
        "selling_price": round(sp, 2),
        "cost_price": round(cp, 2),
        "cost_price_source": cost_price_source or "SYNTHETIC_DEMO",
        "estimated_unit_gross_profit": round(unit_profit, 2),
        "estimated_gross_margin_ratio": round(margin_ratio, 6),
        "estimated_gross_margin_pct": round(margin_ratio * 100.0, 2),
        "is_negative_margin": bool(unit_profit < 0),
        "reason": "COMPUTED",
    }


def fit_profitability_normalization_params(catalogue_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Fit profitability normalization bounds strictly on eligible catalogue prices/costs.
    Uses log1p + 95th percentile cap on positive unit gross profit so high-ticket sacks
    never monopolize rankings over everyday profitable items.
    """
    unit_profits: List[float] = []
    margin_ratios: List[float] = []
    for item in catalogue_items:
        cp = item.get("cost_price") if "cost_price" in item else item.get("costPrice")
        cp_src = item.get("cost_price_source") or item.get("costPriceSource")
        m = compute_product_margin_metrics(
            item.get("price"),
            cp,
            cp_src,
        )
        if m["available"]:
            unit_profits.append(max(0.0, float(m["estimated_unit_gross_profit"])))
            margin_ratios.append(max(0.0, float(m["estimated_gross_margin_ratio"])))

    return {
        "unit_profit_log_p95": fit_minmax_params(unit_profits, use_log1p=True, upper_percentile=95.0),
        "margin_ratio_minmax": fit_minmax_params(margin_ratios, use_log1p=False),
    }


def compute_profitability_score(
    selling_price: Optional[float],
    cost_price: Optional[float],
    cost_price_source: Optional[str],
    norm_params: Dict[str, Any],
    config: EnhancedMBAConfig,
) -> Dict[str, Any]:
    raw = compute_product_margin_metrics(selling_price, cost_price, cost_price_source)
    if not raw["available"]:
        return {
            "available": False,
            "score": None,
            **raw,
        }

    up = float(raw["estimated_unit_gross_profit"])
    mr = float(raw["estimated_gross_margin_ratio"])
    # Negative margins map strictly to 0.0 score while remaining flagged cleanly
    norm_up = 0.0 if up <= 0 else apply_minmax(up, norm_params["unit_profit_log_p95"], constant_default=0.5)
    norm_mr = 0.0 if mr <= 0 else apply_minmax(mr, norm_params["margin_ratio_minmax"], constant_default=0.5)
    assert norm_up is not None and norm_mr is not None

    score = config.prof_w_unit_profit * norm_up + config.prof_w_margin_ratio * norm_mr
    return {
        **raw,
        "available": True,
        "score": clip01(score),
        "subscores": {
            "normalized_unit_gross_profit": round(norm_up, 6),
            "normalized_gross_margin_ratio": round(norm_mr, 6),
        },
    }
