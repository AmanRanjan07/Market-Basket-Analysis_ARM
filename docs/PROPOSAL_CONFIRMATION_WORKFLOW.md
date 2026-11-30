# BasketIQ Phase 8 — Proposal Confirmation Workflow (`docs/PROPOSAL_CONFIRMATION_WORKFLOW.md`)

**Modules:** `ai-service/assistant_engine/proposals.py`, `backend/src/main/java/com/smartgrocery/ai/AiController.java`, `frontend/src/components/assistant/AssistantMealPlanCard.jsx`

1. **Non-Mutating Draft Stage:** Meal plans and chat suggestions emit a `ShoppingProposal` (`status="DRAFT"`) containing selected items, unit/pack breakdowns, and checkout-aligned totals. No cart mutation occurs during planning.
2. **Interactive Customer Review:** Shoppers toggle pantry items, adjust pack steppers (`+`/`-`), or swap alternative in-stock packs cleanly inside `AssistantMealPlanCard.jsx`.
3. **Pre-Confirm Revalidation (`POST /api/ai/assistant/proposal/validate`):** Re-checks selected SKUs against current catalogue availability, `active` flag, live price, and stock count, returning `status="STALE"` + explicit `staleWarnings` if any item changed since drafting.
4. **Authenticated Transactional Confirmation (`POST /api/ai/assistant/proposal/confirm`):**
   - Strictly requires `ROLE_USER` or `ROLE_ADMIN`.
   - Aggregates duplicate `productId` lines, verifies live `ProductRepository` existence, `active == true`, and `stockQuantity >= requestedQty`, and applies an 8-second `proposalId`-keyed idempotency guard against double-click replays before calling `CartService.addToCart()`.
