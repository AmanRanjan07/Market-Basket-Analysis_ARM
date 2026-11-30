"""Deterministic ₹ budget evaluation & heuristic optimizer aligned with Spring Boot OrderService."""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import List, Optional, Tuple

from .config import FREE_DELIVERY_THRESHOLD, STANDARD_DELIVERY_FEE
from .schemas import BudgetBreakdown, MatchedIngredientLine
from .units import compute_pack_plan, parse_quantity_string


def _to_dec(value: float | int | Decimal) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_delivery_fee(items_subtotal: Decimal) -> Decimal:
    """Align delivery charges exactly with backend OrderService.java (>= ₹500 free, else ₹40)."""
    if items_subtotal <= Decimal("0.00"):
        return Decimal("0.00")
    if items_subtotal >= FREE_DELIVERY_THRESHOLD:
        return Decimal("0.00")
    return STANDARD_DELIVERY_FEE


def evaluate_budget(
    lines: List[MatchedIngredientLine],
    budget_target: Optional[float],
    budget_mode: str = "strict",
    optimization_applied: bool = False,
    optimization_notes: Optional[List[str]] = None,
) -> BudgetBreakdown:
    subtotal = Decimal("0.00")
    unmatched_required = 0

    for line in lines:
        if line.matchStatus == "UNMATCHED" and line.required:
            unmatched_required += 1
        if line.selected and line.matchedProduct and line.pricePerPack is not None and line.packQuantity > 0:
            subtotal += _to_dec(line.pricePerPack) * Decimal(line.packQuantity)

    subtotal = subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    delivery_fee = compute_delivery_fee(subtotal)
    total_payable = (subtotal + delivery_fee).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    amount_to_free = (
        max(Decimal("0.00"), FREE_DELIVERY_THRESHOLD - subtotal)
        if Decimal("0.00") < subtotal < FREE_DELIVERY_THRESHOLD
        else Decimal("0.00")
    )

    notes = list(optimization_notes or [])
    mode = "flexible" if budget_mode == "flexible" else "strict"

    if unmatched_required > 0 and subtotal <= Decimal("0.00"):
        return BudgetBreakdown(
            mode=mode,
            budgetTarget=budget_target,
            itemsSubtotal=0.0,
            deliveryFee=0.0,
            taxAmount=0.0,
            discountAmount=0.0,
            totalPayableEstimate=0.0,
            freeDeliveryThreshold=float(FREE_DELIVERY_THRESHOLD),
            amountToFreeDelivery=0.0,
            status="INCOMPLETE_PLAN",
            budgetWarning=False,
            budgetDifference=0.0,
            optimizationApplied=optimization_applied,
            optimizationNotes=notes + ["Required items are unmatched in the store catalogue."],
        )

    if budget_target is None or budget_target <= 0:
        return BudgetBreakdown(
            mode=mode,
            budgetTarget=None,
            itemsSubtotal=float(subtotal),
            deliveryFee=float(delivery_fee),
            taxAmount=0.0,
            discountAmount=0.0,
            totalPayableEstimate=float(total_payable),
            freeDeliveryThreshold=float(FREE_DELIVERY_THRESHOLD),
            amountToFreeDelivery=float(amount_to_free),
            status="INCOMPLETE_PLAN" if unmatched_required > 0 else "NO_BUDGET_SET",
            budgetWarning=False,
            budgetDifference=0.0,
            optimizationApplied=optimization_applied,
            optimizationNotes=notes,
        )

    target_dec = _to_dec(budget_target)
    effective_total = total_payable if mode == "strict" else subtotal
    diff = (effective_total - target_dec).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if effective_total <= target_dec:
        near_threshold = target_dec * Decimal("0.92")
        status = "NEAR_BUDGET" if effective_total >= near_threshold else "WITHIN_BUDGET"
        warning = False
        diff_out = 0.0
    elif mode == "flexible" and total_payable <= (target_dec * Decimal("1.10")):
        status = "NEAR_BUDGET"
        warning = False
        diff_out = float(diff)
    else:
        status = "OVER_BUDGET"
        warning = True
        diff_out = float(diff)

    return BudgetBreakdown(
        mode=mode,
        budgetTarget=float(target_dec),
        itemsSubtotal=float(subtotal),
        deliveryFee=float(delivery_fee),
        taxAmount=0.0,
        discountAmount=0.0,
        totalPayableEstimate=float(total_payable),
        freeDeliveryThreshold=float(FREE_DELIVERY_THRESHOLD),
        amountToFreeDelivery=float(amount_to_free),
        status=status,
        budgetWarning=warning,
        budgetDifference=diff_out,
        optimizationApplied=optimization_applied,
        optimizationNotes=notes,
    )


def optimize_lines_for_budget(
    lines: List[MatchedIngredientLine],
    budget_target: Optional[float],
    budget_mode: str = "strict",
) -> Tuple[List[MatchedIngredientLine], BudgetBreakdown]:
    """
    Deterministic heuristic budget optimizer:
    1) Drop optional non-required items (highest lineCost first)
    2) Swap to cheaper compatible alternative packs when it reduces spend
    3) Exclude pantry staples if strict target still exceeded
    """
    working = [line.model_copy(deep=True) for line in lines]
    notes: List[str] = []
    changed = False

    initial_bd = evaluate_budget(working, budget_target, budget_mode)
    if budget_target is None or not initial_bd.budgetWarning:
        return working, initial_bd

    # Step 1: prune optional items first
    optional_indices = sorted(
        [i for i, l in enumerate(working) if l.selected and not l.required],
        key=lambda i: -working[i].lineCost,
    )
    for idx in optional_indices:
        working[idx].selected = False
        notes.append(f"Removed optional item '{working[idx].ingredientName}' to stay within ₹{budget_target:.0f}.")
        changed = True
        bd = evaluate_budget(working, budget_target, budget_mode, changed, notes)
        if not bd.budgetWarning:
            return working, bd

    # Step 2: swap to cheaper eligible alternative SKUs when savings > 0
    for idx, line in enumerate(working):
        if not line.selected or not line.matchedProduct or not line.alternatives:
            continue
        parsed = parse_quantity_string(line.recipeQuantity)
        req_qty = parsed[0] if parsed else None
        req_unit = line.recipeQuantity.split()[-1] if (parsed and " " in line.recipeQuantity) else (parsed[1].base_unit if parsed else None)
        best_alt = None
        best_alt_cost = Decimal(str(line.lineCost))
        best_plan = None

        for alt in line.alternatives:
            if not alt.active or alt.stockQuantity <= 0:
                continue
            plan = compute_pack_plan(
                req_qty,
                req_unit,
                Decimal(str(alt.packageQty)) if alt.packageQty else None,
                alt.packageUnit,
            )
            if not plan.compatible:
                continue
            packs = min(max(1, plan.pack_count), alt.stockQuantity)
            alt_cost = _to_dec(alt.price) * Decimal(packs)
            if alt_cost < best_alt_cost:
                best_alt = alt
                best_alt_cost = alt_cost
                best_plan = (packs, plan)

        if best_alt is not None and best_plan is not None:
            packs, plan = best_plan
            old_name = line.matchedProduct.name
            working[idx].matchedProduct = best_alt
            working[idx].pricePerPack = best_alt.price
            working[idx].packQuantity = packs
            working[idx].packDescription = plan.total_supplied_display
            working[idx].unusedQuantity = plan.unused_display
            working[idx].lineCost = float(best_alt_cost)
            working[idx].substitutionApplied = True
            working[idx].substitutionReason = f"Swapped '{old_name}' for lower-cost '{best_alt.name}'."
            notes.append(working[idx].substitutionReason)
            changed = True
            bd = evaluate_budget(working, budget_target, budget_mode, changed, notes)
            if not bd.budgetWarning:
                return working, bd

    # Required ingredients are NEVER silently removed to satisfy a budget.
    # If strict target is still exceeded after pruning optional items & swapping cheaper packs,
    # keep required items selected and inform the user transparently.
    bd_after_swaps = evaluate_budget(working, budget_target, budget_mode, changed, notes)
    if bd_after_swaps.budgetWarning:
        notes.append("All required items kept selected; uncheck any pantry staples you already own or swap packs to cut cost further.")
        return working, evaluate_budget(working, budget_target, budget_mode, changed, notes)

    return working, bd_after_swaps
