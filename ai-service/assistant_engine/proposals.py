"""Shopping proposal construction & live catalogue revalidation before cart mutation."""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Dict, List, Optional

from .budget import evaluate_budget
from .schemas import (
    BudgetBreakdown,
    CatalogProductSummary,
    MatchedIngredientLine,
    ProposalItem,
    ShoppingProposal,
)


def build_proposal_from_lines(
    *,
    title: str,
    dish_names: List[str],
    servings: int,
    lines: List[MatchedIngredientLine],
    budget_breakdown: BudgetBreakdown,
    proposal_id: Optional[str] = None,
) -> ShoppingProposal:
    items: List[ProposalItem] = []
    unmatched_count = 0

    for line in lines:
        if line.matchStatus == "UNMATCHED" and line.required:
            unmatched_count += 1
        if not line.selected or not line.matchedProduct or line.packQuantity <= 0:
            continue
        prod = line.matchedProduct
        line_total = round(float(Decimal(str(prod.price)) * Decimal(line.packQuantity)), 2)
        items.append(
            ProposalItem(
                productId=prod.id,
                sku=prod.sku,
                name=prod.name,
                unit=prod.unit,
                imageUrl=prod.imageUrl,
                price=prod.price,
                quantity=line.packQuantity,
                lineTotal=line_total,
                source="REQUIRED_MEAL" if line.required else "OPTIONAL_MEAL",
                inStock=prod.stockQuantity > 0,
                stockQuantity=prod.stockQuantity,
                active=prod.active,
                selected=True,
            )
        )

    return ShoppingProposal(
        proposalId=proposal_id or f"prop_{uuid.uuid4().hex[:10]}",
        title=title,
        dishNames=dish_names,
        servings=servings,
        status="DRAFT",
        items=items,
        budget=budget_breakdown,
        unmatchedCount=unmatched_count,
        staleWarnings=[],
    )


def validate_proposal_against_catalogue(
    proposal_items: List[ProposalItem],
    catalogue: List[CatalogProductSummary],
    budget_target: Optional[float] = None,
    budget_mode: str = "strict",
    proposal_id: Optional[str] = None,
) -> ShoppingProposal:
    """Re-verify every proposed item against current active state, stock, and live price."""
    by_id: Dict[int, CatalogProductSummary] = {p.id: p for p in catalogue if p.id is not None}
    by_sku: Dict[str, CatalogProductSummary] = {p.sku: p for p in catalogue if p.sku}

    validated_items: List[ProposalItem] = []
    stale_warnings: List[str] = []

    for item in proposal_items:
        if not item.selected:
            continue
        live: Optional[CatalogProductSummary] = None
        if item.productId is not None and item.productId in by_id:
            live = by_id[item.productId]
        elif item.sku and item.sku in by_sku:
            live = by_sku[item.sku]

        if live is None:
            stale_warnings.append(f"'{item.name}' is no longer present in the store catalogue and was unselected.")
            continue
        if not live.active:
            stale_warnings.append(f"'{live.name}' is currently inactive and cannot be added.")
            continue
        if live.stockQuantity <= 0:
            stale_warnings.append(f"'{live.name}' is now out of stock.")
            continue

        qty = item.quantity
        if qty > live.stockQuantity:
            stale_warnings.append(
                f"'{live.name}' stock reduced to {live.stockQuantity}; quantity adjusted from {qty}."
            )
            qty = live.stockQuantity

        if abs(live.price - item.price) > 0.01:
            stale_warnings.append(
                f"'{live.name}' price updated from ₹{item.price:.2f} to ₹{live.price:.2f}."
            )

        line_total = round(float(Decimal(str(live.price)) * Decimal(qty)), 2)
        validated_items.append(
            ProposalItem(
                productId=live.id,
                sku=live.sku,
                name=live.name,
                unit=live.unit,
                imageUrl=live.imageUrl,
                price=live.price,
                quantity=qty,
                lineTotal=line_total,
                source=item.source,
                inStock=True,
                stockQuantity=live.stockQuantity,
                active=True,
                selected=True,
            )
        )

    pseudo_lines = [
        MatchedIngredientLine(
            ingredientName=it.name,
            normalizedConcept=it.sku or it.name,
            recipeQuantity=f"{it.quantity} pack",
            required=True,
            matchStatus="MATCHED",
            matchedProduct=CatalogProductSummary(
                id=it.productId,
                sku=it.sku,
                name=it.name,
                price=it.price,
                unit=it.unit,
                stockQuantity=it.stockQuantity,
                active=it.active,
            ),
            selected=True,
            packQuantity=it.quantity,
            pricePerPack=it.price,
            lineCost=it.lineTotal,
            inStock=True,
        )
        for it in validated_items
    ]
    bd = evaluate_budget(pseudo_lines, budget_target, budget_mode)

    return ShoppingProposal(
        proposalId=proposal_id or f"prop_{uuid.uuid4().hex[:10]}",
        title="Validated Basket Proposal",
        status="STALE" if stale_warnings else "VALIDATED",
        items=validated_items,
        budget=bd,
        staleWarnings=stale_warnings,
    )
