# Phase 2 Test & Verification Report

**Execution Date:** 2026-11-25  
**Environment:** Windows, Java 21, Maven 3.x, Node/Vite 5.4.21, Python 3.11.9 (`ai-service/.venv`), H2 in-memory DB (`test` profile).  
**External API Policy:** Zero live Razorpay transactions, zero live Gemini API calls, zero deserialization of legacy `recommender.pkl`.

---

## 1. Spring Boot Backend Tests (`mvn -f backend/pom.xml test`)

- **Command:** `mvn -f backend/pom.xml test`
- **Result:** **PASS — 39 tests run, 0 failures, 0 errors, 0 skipped** (45.75 s)

| Test Class | Tests | Status | Verified Coverage |
|---|---:|---|---|
| `AuthServiceTest` | 8 | PASS | Registration, duplicate email, login, invalid password, password change, mocked `GoogleTokenVerifier` success / unverified email / audience mismatch |
| `CartServiceTest` | 3 | PASS | Add to cart, stock overflow rejection, inactive product rejection |
| `OrderServiceTest` | 9 | PASS | Checkout atomic stock decrement, concurrent stock exhaustion, payment verification success, cross-order `razorpayOrderId` mismatch, unauthorized `AccessDeniedException`, duplicate `gatewayPaymentId` rejection, invalid signature stock restoration, duplicate failed webhook single-restoration, cancellation stock restoration |
| `OrderStatusTest` | 6 | PASS | Order state machine valid/invalid transitions & idempotency |
| `RazorpayServiceTest` | 7 | PASS | Explicit simulation enabled/disabled, simulation disabled when live key configured, genuine HMAC-SHA256 payment & webhook signature verification, blank/placeholder rejection |
| `SecurityIntegrationTest` (`@SpringBootTest` + `MockMvc`) | 6 | PASS | Internal endpoint missing/wrong/valid `X-Internal-Secret`, webhook missing (`400`)/invalid (`401`)/valid (`200`) + duplicate idempotency, cross-user order & payment verification (`403`), guest `userId` spoofing prevention on `/api/ai/chat`, admin authorization (`403`) & DTO validation (`400`), product `sortBy`/`sortDir` allowlist (`400`), writable cart creation on `GET /api/cart` (`200`) |

---

## 2. Python AI Service Tests (`ai-service/.venv/Scripts/python.exe -m pytest -v`)

- **Command:** `ai-service/.venv/Scripts/python.exe -m pytest -v`
- **Result:** **PASS — 13 tests run, 0 failures, 0 skipped** (7.59 s)

| Test | Status | Verified Coverage |
|---|---|---|
| `test_required_modules_importable` | PASS | FastAPI, Uvicorn, Pydantic, Pandas, NumPy, python-dotenv, HTTPX, LangChain Core |
| `test_health_endpoint_minimal` | PASS | Minimal `/health` payload (`BasketIQ AI Service`, `model_loaded: False`, no secret exposure) |
| `test_protected_endpoints_reject_missing_blank_invalid_secret` (6 routes) | PASS | Missing, whitespace-only, and wrong `X-Internal-Secret` rejected (`401`) on `/recommend/1`, `/recommendations/cart`, `/recommendations/product`, `/chat`, `/meal-to-cart/plan`, `/model/info` |
| `test_protected_endpoint_fails_closed_when_server_secret_unconfigured` | PASS | Empty `AI_INTERNAL_KEY` fails closed (`503`) |
| `test_protected_endpoint_rejects_known_placeholder_secret` | PASS | Known insecure default secret rejected (`503`) |
| `test_authorized_cart_recommendation_has_no_fabricated_mba_metrics` | PASS | `support`, `confidence`, `lift` are `None`; `isAssociationRule=False`, `metricsAvailable=False` |
| `test_meal_planner_unmatched_ingredients_never_invent_price_or_stock` | PASS | Unmatched items return `matchStatus="UNMATCHED"`, `pricePerPack=None`, `inStock=False`, `selected=False`, `estimatedCost=0.0` |
| `test_chat_endpoint_sanitizes_llm_errors_and_uses_mocked_llm` | PASS | Mocked LLM failure does not leak internal error text; branding updated to BasketIQ |

---

## 3. Frontend Production Build & Bundle Scan

- **Command:** `npm --prefix frontend run build`
- **Result:** **PASS** — Vite 5.4.21 transformed 1,589 modules in 6.88 s (`dist/index.html` 1.51 kB, `dist/assets/index-BbwRw6Fo.css` 37.17 kB, `dist/assets/index-mVPcO27I.js` 355.25 kB).
- **Redacted Bundle Secret Scan:** Scanned `frontend/dist/assets/*.js` and `frontend/dist/index.html` for Google API key prefixes, live Razorpay keys, default JWT/internal hex secrets, and demo passwords: **0 matches (`hits={}`)**.

---

## 4. Remaining Testing Scope (Deferred to Later Phases)

- Automated frontend component/E2E tests (React Testing Library / Playwright) and live-browser projector layout verification across 1366×768 and 1920×1080 (Phase 7/10).
- Flyway `V1`/`V2` + `V3` migration verification against a live MySQL 8 instance (Phase 3/6).
- Genuine FP-Growth/ECLAT mathematical accuracy and Traditional vs. Enhanced MBA experiment tests (Phase 4–9).
