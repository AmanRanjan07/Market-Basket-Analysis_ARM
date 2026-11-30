"""Phase 6 Enhanced MBA bridge for BasketIQ Assistant 'Smart Basket Additions' & 'Why this?'."""

from __future__ import annotations

import logging
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from enhanced_mba.service import enhanced_mba_service

from .schemas import CatalogProductSummary, SmartAdditionItem, ToolCallTrace

logger = logging.getLogger(__name__)
IST = timezone(timedelta(hours=5, minutes=30))


def current_ist_context_key() -> str:
    hour = datetime.now(IST).hour
    if 6 <= hour <= 11:
        return "period:MORNING"
    if 12 <= hour <= 16:
        return "period:AFTERNOON"
    if 17 <= hour <= 20:
        return "period:EVENING"
    return "period:NIGHT"


def get_smart_basket_additions(
    *,
    basket_skus: List[str],
    catalogue: List[CatalogProductSummary],
    exclude_skus: Optional[set[str]] = None,
    customer_id: Optional[str] = None,
    limit: int = 3,
    weight_profile: str = "balanced",
) -> Tuple[List[SmartAdditionItem], ToolCallTrace]:
    """
    Invoke genuine Phase 6 Enhanced MBA ranking for complementary suggestions.
    Strictly sets include_admin_breakdown=False so wholesale cost/margin remain confidential.
    """
    t0 = time.perf_counter()
    if not catalogue:
        return [], ToolCallTrace(tool="get_mba_recommendations", status="EMPTY", durationMs=0.0, itemCount=0)

    sku_map: Dict[str, CatalogProductSummary] = {
        p.sku: p for p in catalogue if p.sku and p.active and p.stockQuantity > 0
    }
    active_skus = set(sku_map.keys())
    excluded = set(exclude_skus or set()) | {s for s in basket_skus if s}
    clean_basket = [s for s in basket_skus if s in sku_map]
    mode = "enhanced_mba" if clean_basket else "popularity_fallback"

    try:
        res = enhanced_mba_service.recommend(
            dataset_id="basketiq_synthetic",
            basket_items=clean_basket,
            customer_id=customer_id,
            context_key=current_ist_context_key(),
            mode=mode,
            weight_profile=weight_profile,
            limit=max(1, min(limit + 4, 12)),
            include_admin_breakdown=False,
            active_skus=active_skus,
        )
    except Exception as exc:
        logger.warning("Enhanced MBA call failed safely: %s", type(exc).__name__)
        dur = round((time.perf_counter() - t0) * 1000, 2)
        return [], ToolCallTrace(tool="get_mba_recommendations", status="ERROR", durationMs=dur, itemCount=0)

    additions: List[SmartAdditionItem] = []
    for row in res.get("recommendations", []):
        sku = row.get("sku") or row.get("productId")
        if not sku or sku in excluded or sku not in sku_map:
            continue
        prod = sku_map[sku]
        is_rule = bool(row.get("isAssociationRule"))
        bvs = round(float(row.get("businessValueScore", 0.0)), 4)
        reason = str(row.get("reason") or "").strip()

        if is_rule:
            ant = ", ".join(row.get("antecedents", []))
            conf = row.get("confidence")
            lift = row.get("lift")
            metrics_txt = (
                f"Confidence {float(conf)*100:.0f}%, Lift {float(lift):.2f}x"
                if conf is not None and lift is not None
                else "Strong association rule"
            )
            why_this = (
                f"Paired with {ant or 'your basket'} via BasketIQ Enhanced MBA "
                f"(BVS {bvs:.2f}, {metrics_txt}). {reason}"
            ).strip()
        else:
            why_this = f"Recommended via BasketIQ store demand & temporal context (BVS {bvs:.2f}). {reason}".strip()

        # Keep only non-confidential normalized component scores
        raw_comps = row.get("components") or {}
        safe_comps = {
            k: raw_comps.get(k)
            for k in ("associationStrength", "customerRelevance", "temporalRelevance", "stability", "novelty")
            if k in raw_comps
        }

        additions.append(
            SmartAdditionItem(
                product=prod,
                rank=len(additions) + 1,
                bvsScore=bvs,
                reason=reason or "Complementary basket match",
                whyThis=why_this,
                isAssociationRule=is_rule,
                modeUsed=str(res.get("modeUsed") or mode),
                components=safe_comps,
            )
        )
        if len(additions) >= limit:
            break

    dur = round((time.perf_counter() - t0) * 1000, 2)
    return additions, ToolCallTrace(
        tool="get_mba_recommendations",
        status="OK" if additions else "EMPTY",
        durationMs=dur,
        itemCount=len(additions),
    )


def explain_sku_recommendation(
    *,
    basket_skus: List[str],
    target_sku: str,
    customer_id: Optional[str] = None,
) -> Optional[str]:
    try:
        exp = enhanced_mba_service.explain_recommendation(
            dataset_id="basketiq_synthetic",
            basket_items=basket_skus,
            target_item=target_sku,
            customer_id=customer_id,
            context_key=current_ist_context_key(),
            weight_profile="balanced",
            include_admin_breakdown=False,
        )
        if not exp:
            return None
        bvs = exp.get("businessValueScore")
        reason = exp.get("reason") or exp.get("explanationSummary")
        return f"BVS {float(bvs):.2f}: {reason}" if bvs is not None and reason else reason
    except Exception:
        return None
