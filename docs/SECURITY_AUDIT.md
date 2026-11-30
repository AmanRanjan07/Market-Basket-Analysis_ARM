# Security Audit Baseline & Phase 2 Remediation Status

**Scope:** Authentication, Internal Service Auth, Payment/Webhook Security, Authorization & Ownership, CORS, Input Validation, Error Handling, Logging, and Credential Hygiene across `backend/`, `ai-service/`, `frontend/`, and configuration files.  
**Redaction Policy:** All secrets, API keys, passwords, and tokens are strictly redacted. Only file paths, line numbers, and structural findings are reported.

---

## Summary by Severity (Phase 1 Baseline -> Phase 2 Status)

| Severity | Phase 1 Count | Phase 2 Status | Findings |
|---|---:|---|---|
| **Critical** | 4 | **4 Remediated & Tested** | `SEC-01` Internal auth bypass, `SEC-02` Webhook signature bypass, `SEC-03` Unbound Razorpay order ID & simulation bypass, `SEC-04` Tracked credential defaults |
| **High** | 4 | **4 Remediated & Tested** | `SEC-05` Hardcoded JWT/internal defaults, `SEC-06` Google OAuth `aud` & JWKs validation, `SEC-07` Guest `userId` spoofing, `SEC-08` FastAPI wildcard CORS |
| **Medium** | 5 | **4 Remediated / 1 Documented** | `SEC-09`–`SEC-12` Remediated; `SEC-13` Demo credentials removed from `LoginPage.jsx` (`localStorage` JWT trade-off documented) |
| **Low** | 2 | **1 Remediated / 1 Documented** | `SEC-14` Password min length aligned (`8` chars); `SEC-15` documented for OAuth users |

*(Full Phase 2 implementation details and verification evidence are recorded in [PHASE_2_SECURITY_IMPLEMENTATION.md](./PHASE_2_SECURITY_IMPLEMENTATION.md) and [TEST_REPORT_PHASE_2.md](./TEST_REPORT_PHASE_2.md).)*

---

## 1. Critical Findings

### SEC-01: FastAPI Internal Auth Bypass on Missing Header
- **Evidence:** `ai-service/main.py:42-45`
- **Code Pattern:** `if x_internal_secret and x_internal_secret != AI_INTERNAL_KEY: raise HTTPException(401)`
- **Impact:** If a caller omits `X-Internal-Secret` (or sends an empty string), `verify_secret` returns `True`. All `/recommend/*`, `/recommendations/*`, `/chat`, and `/meal-to-cart/plan` endpoints are exposed without authentication, allowing unauthorized callers to invoke Gemini API quota or query internal store data.
- **Remediation:** Require `x_internal_secret` to be non-empty, fail closed if `AI_INTERNAL_KEY` is unset/placeholder in non-test environments, and compare using `hmac.compare_digest`.

### SEC-02: Razorpay Webhook Signature Verification Bypass
- **Evidence:** `backend/src/main/java/com/smartgrocery/payment/PaymentController.java:50-56`, `SecurityConfig.java:63`
- **Code Pattern:** `/api/payments/razorpay/webhook` is `permitAll()`. `handleWebhook` only verifies `X-Razorpay-Signature` `if (signature != null && !signature.isBlank())`.
- **Impact:** An unauthenticated attacker can POST a forged `{"event":"payment.captured", ...}` payload without the `X-Razorpay-Signature` header and mark any `PENDING_PAYMENT` order as `CONFIRMED` (`PaymentStatus.SUCCESS`) without paying.
- **Remediation:** Reject any webhook request with missing/blank `X-Razorpay-Signature` (`400`/`401`), require non-placeholder `RAZORPAY_WEBHOOK_SECRET`, and enforce `id` presence or deterministic payload hash for idempotency.

### SEC-03: Unbound Razorpay Order ID & Unconditional Simulation Signature Bypass
- **Evidence:** `backend/src/main/java/com/smartgrocery/order/OrderService.java:155-159`, `backend/src/main/java/com/smartgrocery/payment/RazorpayService.java:58-61`
- **Findings:**
  1. `OrderService.verifyPayment` fetches `Payment` for `request.getInternalOrderId()`, but **never verifies** that `request.getRazorpayOrderId()` equals `payment.getGatewayOrderId()`. An attacker can pay for a low-value Order A and submit Order A's `(razorpayOrderId, razorpayPaymentId, razorpaySignature)` alongside `internalOrderId = Order B` to confirm high-value Order B.
  2. `RazorpayService.verifySignature` returns `true` whenever `razorpayOrderId.startsWith("order_sim_") && "test_signature".equals(signature)`, regardless of whether live/real Razorpay keys are configured or whether simulation mode is enabled.
- **Remediation:** Assert `payment.getGatewayOrderId().equals(request.getRazorpayOrderId())` before signature check; restrict simulated order/signature acceptance strictly to explicit simulation/dev-mock configuration when real Razorpay keys are not active.

### SEC-04: Non-Placeholder Credentials Committed in Tracked Files
- **Evidence (redacted):**
  - `backend/src/main/resources/application.properties:19-20` — non-placeholder Razorpay key ID and key secret defaults (`${RAZORPAY_KEY_ID:<non-placeholder>}`, `${RAZORPAY_KEY_SECRET:<non-placeholder>}`).
  - `backend/src/main/resources/application-dev.properties:4` — hardcoded MySQL password fallback (`${SPRING_DATASOURCE_PASSWORD:<non-placeholder>}`).
  - `frontend/.env.example:2` — non-placeholder `VITE_RAZORPAY_KEY_ID` value in example template.
- **Local Untracked Files (Redacted Check):**
  - `ai-service/.env` is present (gitignored via `*.env`) and contains `GEMINI_API_KEY` (length 53) and `AI_INTERNAL_KEY` (length 45).
  - `frontend/.env` is present (gitignored) and contains `VITE_RAZORPAY_KEY_ID` (length 23).
  - `backend/.env` and root `.env` are not present.
- **Impact:** Tracked configuration and example files risk leaking live/test credentials and database passwords into version control history.
- **Remediation:** Replace all tracked defaults in `application.properties`, `application-dev.properties`, and `frontend/.env.example` with explicit empty/placeholder defaults (preserving untracked local `.env` files). Recommend rotating exposed test keys/passwords separately by the owner.

---

## 2. High-Severity Findings

### SEC-05: Hardcoded Default JWT Secret & Internal Service Secret
- **Evidence:** `AppProperties.java:23, 29`, `application.properties:15, 17`, `ai-service/main.py:14`, `ai-service/assistant.py:14`, `.env.example:17, 31, 39`, `backend/.env.example:7, 17`, `ai-service/.env.example:3`, `README.md:127, 141, 150`.
- **Impact:** Anyone reading the repository knows the default HMAC signing key for JWTs (enabling token forgery for `ROLE_ADMIN`) and the default `X-Internal-Secret` if environment variables are not overridden.
- **Remediation:** Remove hardcoded production-like defaults from source code and `.env.example` / `README.md` (use clear `CHANGE_ME_...` placeholders in docs/examples and fail fast on startup outside `test` profile if secrets are missing or weak).

### SEC-06: Google OAuth Token Verification Missing Audience (`aud`) Check
- **Evidence:** `backend/src/main/java/com/smartgrocery/auth/AuthService.java:94-110`
- **Impact:** `googleLogin` validates `id_token` via Google's `tokeninfo` endpoint and checks `sub`, `email`, and `email_verified`, but never verifies `payload.get("aud")` matches the application's configured `GOOGLE_CLIENT_ID`. Any Google ID token minted for an unrelated third-party app could be replayed to authenticate as that email.
- **Remediation:** Validate `aud` against `spring.security.oauth2.client.registration.google.client-id` (and `iss` in `{accounts.google.com, https://accounts.google.com}`), and fail closed if Google OAuth client ID is still a placeholder.

### SEC-07: Guest `userId` Spoofing on AI Endpoints
- **Evidence:** `backend/src/main/java/com/smartgrocery/ai/AiController.java:28-54`, `SecurityConfig.java:61`
- **Impact:** `/api/ai/chat` and `/api/ai/meal-to-cart/plan` are `permitAll()`. When `principal == null` (unauthenticated caller), `AiController` forwards `new HashMap<>(request)` directly, allowing a caller to pass `"userId": 1` in the JSON body.
- **Remediation:** Explicitly strip/remove `userId` from the forwarded map whenever `principal == null`, and always overwrite `userId` from `principal.getId()` when authenticated (or accept a validated DTO instead of raw `Map<String, Object>`).

### SEC-08: Overly Permissive FastAPI CORS Configuration
- **Evidence:** `ai-service/main.py:32-38`
- **Code Pattern:** `allow_origins=["*"]`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`
- **Impact:** FastAPI is an internal service intended only for Spring Boot backend calls, yet accepts cross-origin requests from any origin (`*` + `allow_credentials=True` is also invalid per CORS specification and reflected as caller origin by Starlette).
- **Remediation:** Restrict FastAPI CORS to configured backend origins (or disable browser CORS altogether on internal-only AI service). Note: Spring Boot CORS (`SecurityConfig.java:80-92`) properly uses explicit origin allowlists from `app.cors.allowed-origins`.

---

## 3. Medium- & Low-Severity Findings

| ID | Severity | Component & Evidence | Issue & Remediation |
|---|---|---|---|
| SEC-09 | **Medium** | `App.jsx:52`, `AdminDashboardPage.jsx` | **Missing Frontend Admin Route Guard:** Backend protects `/api/admin/**` with `.hasRole("ADMIN")` (`SecurityConfig.java:67`), which is good; however, React routes `/admin` without checking `user` or `isAdmin`, exposing the admin UI layout to unauthenticated/customer users. Add `ProtectedRoute` / `AdminRoute` wrapper. |
| SEC-10 | **Medium** | `AdminController.java:70-131` | **Unvalidated Admin Product Input:** `createProduct` & `updateProduct` accept raw `Map<String, Object>` with unsafe casts (NPE / `ClassCastException` -> HTTP 500) and no `@DecimalMin` / `@Min(0)` checks on `price` or `stockQuantity`; `updateStock` allows negative stock. Replace with `@Valid` DTOs and `@Min(0)` constraints. |
| SEC-11 | **Medium** | `ProductController.java:33`, `GlobalExceptionHandler.java:52-56`, `assistant.py:230`, `AiServiceProxy.java:54` | **Error Message / Stack Detail Leakage:** Unvalidated `sortBy` triggers `PropertyReferenceException` -> HTTP 500 returning `ex.getMessage()`; `assistant.py:230` appends raw exception `({e})` into user chat replies. Add `sortBy` allowlist and sanitize client error responses while logging details server-side only. |
| SEC-12 | **Medium** | `PaymentController.java:48, 61` | **Webhook Logging & Weak Event ID Fallback:** Line 48 logs the entire raw webhook payload at `INFO`; line 61 falls back to `"evt_" + System.currentTimeMillis()` if `"id"` is missing, weakening replay/idempotency protection. Redact PII in logs and derive deterministic SHA-256 fallback IDs. |
| SEC-13 | **Medium** | `AuthContext.jsx:42,68`, `client.js:14`, `LoginPage.jsx:96-116` | **Frontend Token Storage & Hardcoded Demo Admin Credentials:** JWT stored in `localStorage` is readable by any XSS script; `LoginPage.jsx:103,110` embeds seed customer and admin emails/passwords directly in client JS bundle. Gate quick-login helper behind `import.meta.env.DEV` / non-production flag and remove admin auto-fill in production builds. |
| SEC-14 | **Low** | `RegisterRequest.java:25`, `ChangePasswordRequest.java:14` | **Password Policy Mismatch:** Registration allows 6+ chars, whereas password change requires 8+ chars. Align minimum length (8+ chars) and enforce complexity rules consistently. |
| SEC-15 | **Low** | `AuthService.java:170` | **OAuth User Password Change Bypass Check:** If `user.getPasswordHash() == null`, `changePassword` skips `currentPassword` verification (though DTO requires `@NotBlank`). Enforce explicit "set password" flow or require verification appropriately. |

---

## 4. Ownership & Access Control Verification

| Resource | Verification Status | Evidence |
|---|---|---|
| Cart (`/api/cart/**`) | **Verified Safe** | Uses `principal.getId()` from JWT; `CartService.java:88, 115` verifies `item.getCart().getId().equals(cart.getId())`. |
| Orders (`/api/orders/**`) | **Verified Safe** | `OrderService.java:144, 187, 218` checks `order.getUser().getId().equals(userId)`. |
| Shopping Lists (`/api/shopping-lists/**`) | **Verified Safe** | `ShoppingListService.java:60, 85, 94, 101` uses `findByIdAndUserId(listId, userId)`; `reorderPastOrder` (`:121`) uses `orderRepository.findByIdAndUserId`. |
| Reviews (`/api/reviews/**`) | **Verified Safe** | `ReviewService.java:67` verifies `review.getUser().getId().equals(userId)` on delete; `addOrUpdateReview` scopes by `principal.getId()`. |
| Admin (`/api/admin/**`) | **Verified Hardened (Phase 7 & Phase 9)** | `SecurityConfig.java` enforces `.hasRole("ADMIN")`; `AdminRoute` enforces client route protection (verified in Journey L redirect); Phase 9 `AdminAnalyticsController` allowlists `datasetId`/`algorithm`/`type`, strips PII, and neutralizes CSV formula injection (`=`, `+`, `-`, `@`). Test-only admin seed (`TestAdminInitializer.java`) strictly gated by `@Profile("test")` + conditional property. |
| Internal (`/api/internal/**`) | **Verified Hardened (Phase 2 & Phase 8)** | Spring Boot `InternalServiceAuthFilter.java` + FastAPI `verify_secret` both enforce `X-Internal-Secret`; Phase 8 `InternalCatalogueController` strictly redacts `costPrice` & `costPriceSource`. |
| Assistant & AI (`/api/ai/assistant/**`) | **Verified Hardened (Phase 8)** | `AiController` strips client `userId`/`customerId`/`customerScope`; `security.py` blocks prompt injection, SQL, & credential probes; `tools.py` enforces `ALLOWED_TOOL_NAMES`; `confirm` enforces JWT + live stock check + idempotency; `/metrics` requires `ROLE_ADMIN`. |
