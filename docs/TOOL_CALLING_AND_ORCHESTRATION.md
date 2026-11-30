# BasketIQ Phase 8 — Tool Calling, Multi-Turn State & Proposal Workflow (`docs/TOOL_CALLING_AND_ORCHESTRATION.md`)

*(Covers `tools.py`, `conversation.py`, `proposals.py` architecture)*

## 1. Strict Allowlisted Tool Registry (`tools.py`)
`ALLOWED_TOOL_NAMES`:
- `fetch_catalogue_snapshot`
- `search_products`
- `get_product_by_sku`
- `get_cart_summary`
- `get_mba_recommendations`
- `explain_mba_recommendation`
- `validate_proposal`

Any unallowlisted invocation raises `ToolAccessDeniedError`. All tool payloads pass through `strip_confidential_fields()` removing `costPrice`, `costPriceSource`, and internal wholesale keys.

## 2. Session-Isolated Multi-Turn State (`conversation.py`)
`ConversationSessionStore` maintains TTL-evicted (`1800 s`, max `500` sessions) bounded conversation state (`8` turns, active dishes, servings, budget/mode, dietary filters, excluded pantry concepts, active draft proposal). Session lookup enforces exact `customerScope` ownership (`app_user:<id>` from JWT or hashed guest digest) — mismatched callers automatically receive a clean isolated session.

## 3. Explicit Proposal Validation & Cart Confirmation (`proposals.py`, `AiController.java`)
1. Draft proposals never modify DB carts.
2. Users inspect, toggle pantry checkboxes, adjust pack counts, or swap alternatives in UI.
3. `POST /api/ai/assistant/proposal/validate` detects stale prices, reduced stock, or deactivated products.
4. `POST /api/ai/assistant/proposal/confirm` requires authenticated `USER`/`ADMIN`, revalidates every `productId` against live `ProductRepository` + `stockQuantity`, enforces a short idempotency window (`proposalId`), and atomically updates `CartService`.
