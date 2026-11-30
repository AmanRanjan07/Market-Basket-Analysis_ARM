# BasketIQ Phase 8 — Assistant API Documentation (`docs/ASSISTANT_API_DOCUMENTATION.md`)

## 1. Public / Customer-Facing Spring Boot Endpoints (`/api/ai/assistant/*`)

| Method & Path | Auth | Purpose |
|---|---|---|
| `GET /api/ai/assistant/capabilities` | Public / Optional JWT | Non-sensitive provider mode, threshold (`₹500.00` free delivery), prompt examples |
| `POST /api/ai/assistant/message` | Public / Optional JWT | Unified multi-turn chat, meal planning, comparison, substitutions, MBA additions (server-verified `customerScope` & DB `cartSkus`) |
| `POST /api/ai/assistant/proposal/validate` | Public / Optional JWT | Live re-verification of draft `ShoppingProposal` items against active status, price, stock |
| `POST /api/ai/assistant/reset` | Public / Optional JWT | Clears verified customer session state cleanly |
| `POST /api/ai/assistant/proposal/confirm` | `ROLE_USER` or `ROLE_ADMIN` | Revalidates stock/active/quantity atomically against `ProductRepository`, enforces 8 s idempotency, mutates `CartService` |
| `GET /api/ai/assistant/metrics` | `ROLE_ADMIN` only | Privacy-preserving observability counts and timing snapshot |

Legacy endpoints `/api/ai/chat`, `/api/ai/meal-to-cart/plan`, and `/api/ai/meal-to-cart/confirm-add` remain preserved with Phase 8 grounding and confirmation guards.

## 2. Internal Python FastAPI Endpoints (`X-Internal-Secret`)
- `POST /assistant/message`
- `POST /assistant/proposal/validate`
- `POST /assistant/reset`
- `GET /assistant/capabilities`
- `GET /assistant/metrics`
- `POST /chat` & `POST /meal-to-cart/plan` (compatibility wrappers)

## 3. Authoritative Internal Catalogue Endpoint
- `GET /api/internal/products/catalogue` (`ROLE_INTERNAL_SERVICE` only): Returns sanitized store inventory strictly omitting `costPrice` and `costPriceSource`.
