# BasketIQ Phase 8 — Budget Optimization Methodology (`docs/BUDGET_OPTIMIZATION_METHODOLOGY.md`)

**Module:** `ai-service/assistant_engine/budget.py`

## 1. Checkout-Aligned ₹ Math (`Decimal` Paise Precision)
`compute_delivery_fee()` mirrors `OrderService.java` verbatim:
- $\text{itemsSubtotal} = \sum (\text{pricePerPack} \times \text{packQuantity})$ over `selected == True` matched items (`UNMATCHED` contributes ₹0.00).
- $\text{deliveryFee} = ₹0.00$ if $\text{itemsSubtotal} = 0$ or $\text{itemsSubtotal} \ge ₹500.00$, else $₹40.00$.
- $\text{totalPayableEstimate} = \text{itemsSubtotal} + \text{deliveryFee}$.

## 2. Budget Status Classification
- **`strict` mode (default):** Compares `totalPayableEstimate` against `budgetTarget`. For example, ₹480 items + ₹40 delivery = ₹520 under a strict ₹500 budget classifies as `OVER_BUDGET` (`budgetWarning=True`, `budgetDifference=20.00`).
- **`flexible` mode:** Classifies within $+10\%$ total payable as `NEAR_BUDGET` while preserving full itemized fee transparency.
- **`INCOMPLETE_PLAN`:** Emitted when required ingredients cannot be matched in the store catalogue and purchasable subtotal is ₹0.

## 3. Heuristic Multi-Step Optimizer (`optimize_lines_for_budget`)
When `effectiveTotal > budgetTarget`:
1. **Remove Optional Items First** (`required == False`, highest cost first) with explicit `optimizationNotes`.
2. **Swap to Cheaper Compatible Pack Alternatives** (`alternatives` within the same ingredient concept verifying unit & stock compatibility).
3. **Never Silently Remove Required Items:** Even `isPantryStaple == True` items marked `required == True` remain selected unless the user explicitly excludes them; if still above strict target, `budgetWarning=True` reports exact overage transparently with an advisory tip.
