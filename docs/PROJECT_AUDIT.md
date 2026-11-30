# BasketIQ (formerly SmartGrocery) Project Audit — Final Compliance & Gap Update

**Project:** Market-Basket Analysis and Association-Rule Mining (KL University — CSE-1, Batch 95, Use Case DSCI-07)  
**Guide:** Dr. Burra Lakshmi Ramani  
**Phase 1 Baseline Date:** 2026-11-25 | **Final Gap Audit Date:** 2026-11-27  
**Scope:** Full-stack code audit (`frontend/`, `backend/`, `ai-service/`, `data/`, `scripts/`), end-to-end data flow tracing, dynamic intelligence & model-lifecycle audit, and MySQL readiness check.  
**Security Note:** No secrets, API keys, database passwords, or credentials are included in this document; all credential findings are reported in redacted form.

> **Final Gap Audit Summary (2026-11-27):**  
> - **Completed & Verified Baseline:** 80-product curated storefront (`storefrontVisible`, preserving all 180 research SKUs), **80/80** WebP product packshots (`29` AI + `51` Blender 4.2 Cycles 3D renders), **10/10** WebP category thumbnails, **161/161** automated tests (`96` Python + `65` Java), Vite production build (`1,605` modules), hardened offline projector mode (`28/28` snapshots), and frozen tri-dataset research artifacts (`basketiq_synthetic`, `legacy_instacart`, `uci_online_retail_ii`).  
> - **3 Confirmed Remaining Gaps:**  
>   1. **GAP-1 (P0):** Live dynamic customer intelligence — `enhanced_mba/service.py` only looks up precomputed synthetic profiles in `bundle["profiles_by_cid"]`, so newly registered `app_user:<id>` shoppers with completed orders still receive `NO_HISTORY` cold-start rankings.  
>   2. **GAP-2 (P1):** Operational model refresh workflow — no admin endpoint/pipeline exists to ingest newly completed live orders into an isolated `data/artifacts/operational/` store without touching frozen research artifacts.  
>   3. **GAP-3 (P1):** Live MySQL schema & persistence verification — `MySQL80`/`MYSQL94` services are running, and Flyway `V1`–`V4` exist, but `dev` profile startup and restart persistence against MySQL `smart_grocery` remain unverified pending owner MySQL credentials.  
> - **Detailed Breakdown:** See [FINAL_PROJECT_GAP_ANALYSIS.md](./FINAL_PROJECT_GAP_ANALYSIS.md), [FINAL_ACCEPTANCE_CRITERIA.md](./FINAL_ACCEPTANCE_CRITERIA.md), and [REMAINING_IMPLEMENTATION_PLAN.md](./REMAINING_IMPLEMENTATION_PLAN.md).

> **Phase 5 Update Summary:** Customer behavioural profiling (`ai-service/intelligence/`), interpretable 7-tier RFM segmentation (with explicit Partial RF mode on Legacy A), K-Means unsupervised clustering (`K=2..8` evaluation, 100% JSON centroid parity), customer/category/segment affinities, cold-start tiers, bounded relevance features, `Asia/Kolkata` temporal analytics, and `/intelligence/*` + `/api/intelligence/me` + `AdminCustomerIntelligence.jsx` are complete (`51/51` Python tests, `48/48` Spring Boot tests, Vite build passed). Composite Business Value Score (Phase 6), storefront personalization overhaul (Phase 7), Gemini meal-planner matching (Phase 8), and Research Analytics benchmark dashboard (Phase 9) remain scheduled next.

> **Phase 4 Update Summary:** Genuine FP-Growth (`mlxtend==0.25.0`, CSR sparse encoding) and independent vertical TID-set ECLAT association-rule engines are implemented in `ai-service/mining/`, verified mathematically on hand-calculated fixtures and parity checks (`272` itemsets & `164` rules on `basketiq_synthetic`, `492` itemsets & `1,238` rules on `legacy_instacart`), wired into `/mining/*`, `/api/recommendations/*`, and `/api/admin/mining/*` + `AdminRuleInspector.jsx` (`35/35` Python tests, Vite build passed). Remaining gaps (customer segmentation, temporal scoring, Business Value Score, meal-planner ingredient matching, and research comparison dashboard) belong to Phases 5–9.

> **Phase 3 Update Summary:** Additive Flyway `V3` schema (`categories.{slug, display_order, active}`, `products.{sku, cost_price, provenance, ...}`, `product_external_mapping`), the 10-aisle / 180-SKU BasketIQ supermarket catalogue with 190 SVG assets, the zero-PII internal order bridge (`/api/internal/analytics/*`), and the reproducible Python preprocessing pipeline (`ai-service/pipeline/`, `scripts/run_phase3_pipeline.py`, `scripts/download_kaggle_dataset.py`) are implemented and verified (`43/43` backend tests, `21/21` Python tests, Vite build, and headless browser smoke test on `test` H2 profile). Issues A (FP-Growth/ECLAT) and F (AI assistant matching) plus customer segmentation, temporal analytics, and Business Value Score remain scheduled for Phases 4–9.

> **Phase 2 Update Summary:** Security findings (`SEC-01`–`SEC-08`), foundational bugs (cart read-only transaction, concurrent inventory deduction, payment failure stock restoration, product sort allowlist, admin validation & route guards, error sanitization), Python `.venv` + `pytest` restoration (13/13 passing), and initial **BasketIQ** branding + INR formatting have been implemented and verified (`39/39` backend tests, `13/13` Python tests, Vite production build passing). Remaining data-science gaps (Issues A, C, D, F, and genuine MBA rules) are scheduled for Phases 3–9.

---

## 1. Executive Summary

SmartGrocery is a three-tier e-commerce web application (React 18 + Spring Boot 3.3.5 + Python FastAPI) with functional core shopping workflows (authentication, catalogue, cart, order creation, Razorpay test/live integration, shopping lists, reviews, admin CRUD) and an operational LangChain/Gemini chat + deterministic meal-planner endpoint.

However, from a **Data Science Capstone (DSCI-07: Market-Basket Analysis and Association-Rule Mining)** and **Security Engineering** standpoint, the repository is currently **non-compliant** with its abstract and contains critical defects:

1. **Algorithm Mismatch (Issue A):** `ai-service/train.py` implements matrix factorization with WARP loss (`LightFM` / `PurePythonWARPModel`), **not** FP-Growth or ECLAT. Orphaned FP-Growth artifacts (`data/artifacts/rules_v1.json`, `data/artifacts/model_metadata.json`) and stale references in `README.md` and `scripts/download_kaggle_dataset.py` point to a deleted `ai-service/app/` codebase (`git status` confirms `ai-service/app/` and `ai-service/tests/` were deleted in the working tree).
2. **Hardcoded Analytical Metrics (Issue B):** `ai-service/recommend.py` fabricates constant `support`, `confidence`, and `lift` values (`0.05 / 0.70 / 2.0` and `0.04 / 0.60 / 1.5`) on top of cosine similarity / popularity fallbacks. These fake metrics propagate unchanged through Spring Boot into `ProductDetailPage.jsx` (`"2.0x Lift"`).
3. **Synthetic Toy Dataset & Identity Mismatches (Issues C & D):** Both `ai-service/dataset/` and `data/raw/` contain an identical 300-order, 75-user, 30-product synthetic dataset with structural anomalies (first orders with `reordered=1` and non-zero `days_since_prior_order`, missing `order_number=1` for one user), no calendar dates, no cancellation status, and no cost/margin data. Instacart `user_id` (1..75) and `product_id` (1..30) are implicitly conflated with MySQL `users.id` and `products.id`.
4. **Critical Security Vulnerabilities (Issue E):** `ai-service/main.py` accepts unauthenticated requests when `X-Internal-Secret` is omitted; `PaymentController.java` skips Razorpay webhook signature verification when `X-Razorpay-Signature` is omitted; `OrderService.verifyPayment` does not bind `razorpayOrderId` to the stored `Payment.gatewayOrderId`; `AuthService.googleLogin` does not validate token `aud`; and non-placeholder credentials/secrets are committed in `application.properties`, `application-dev.properties`, and `frontend/.env.example`.
5. **Broken Meal-Planner Ingredient Matching (Issue F):** Substring SQL `LIKE '%term%'` ordered by primary key causes `"salt"` to match `"Salted Butter"` (`id=10`) ahead of `"Iodized Crystal Salt"` (`id=23`), and `"oil"` to match `"Potatoes (Aloo)"` (`id=8`, description contains `"boiling"`) ahead of `"Refined Sunflower Oil"` (`id=26`). Unmatched ingredients fabricate a ₹50.00 in-stock item.
6. **Missing Python Environment & Test Suite:** `ai-service/venv` points to a non-existent author path (`C:\Users\ASUS\...`), `ai-service/tests/` is missing despite `pytest.ini`, and `scripts/download_kaggle_dataset.py` fails to import the deleted `app.recommendations` module.

---

## 2. Existing Architecture & Verified Data Flows

```
┌─────────────────────────────────────────────────────────────────────────┐
│ React 18 + Vite (frontend/, Port 5173)                                  │
│  AuthContext (localStorage JWT) · CartContext · Axios (api/client.js)   │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTP/REST + Bearer JWT
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│ Spring Boot 3.3.5 / Java 21 (backend/, Port 8081)                       │
│  JwtAuthFilter · InternalServiceAuthFilter · Flyway + MySQL 8 (3306)    │
│  Controllers: Auth, Product, Category, Cart, Order, Payment, Review,    │
│               ShoppingList, Admin, Ai, Recommendation, InternalCatalogue│
└──────────────┬───────────────────────────────────────────▲──────────────┘
               │ HTTP + X-Internal-Secret                  │ HTTP + X-Internal-Secret
               ▼                                           │
┌──────────────────────────────────────────────────────────┴──────────────┐
│ FastAPI AI Service (ai-service/, Port 8000)                             │
│  main.py -> recommend.py (PurePythonWARPModel / recommender.pkl)        │
│          -> assistant.py (LangChain ChatGoogleGenerativeAI + RECIPES_DB)│
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Traced Data Flows

1. **Product & Cart Recommendation Flow (Issue B Trace):**
   - `ProductDetailPage.jsx:33` calls `GET /api/recommendations/products/{id}?limit=4` (and `CartDrawer.jsx:21` calls `POST /api/recommendations/cart`).
   - `RecommendationController.java:22-70` & `72-97` forwards to `AiServiceProxy.java:58-80` -> FastAPI `GET /recommendations/product` (`main.py:115-127`) / `POST /recommendations/cart` (`main.py:100-112`).
   - `recommend.py:214-293` computes **cosine similarity over WARP item embeddings** (or `_popular_fallback` if item is missing/model unloaded), then attaches **hardcoded** `support`, `confidence`, `lift`, and `reason`. Note: `recommend.py` does **not** return `antecedentName`, so `RecommendationController.java:41` always emits `"Frequently purchased together with this item"`.
   - `RecommendationController.java:34-42` looks up each returned `productId` directly in MySQL via `productService.getProductById(recProductId)` (no external-to-internal ID mapping) and passes `support`, `confidence`, `lift`, `score` to the React frontend.
   - `ProductDetailPage.jsx:245-249` renders `{rec.lift.toFixed(1)}x Lift` (`2.0x Lift` or `1.5x Lift`) as if mined from historical transactions.
   - **Personalized User Recommendations:** `main.py:82-97` exposes `GET /recommend/{user_id}`, which passes the numeric `user_id` directly into `recommender.recommend_for_user`. However, Spring Boot (`RecommendationController.java`) has **no** endpoint exposing user-level recommendations, and the frontend never requests them.

2. **AI Meal Planner & Chat Flow (Issue F Trace):**
   - `AiAssistantDrawer.jsx:36` calls `POST /api/ai/meal-to-cart/plan` -> `AiController.java:42-54` -> `AiServiceProxy.java:46-56` -> FastAPI `POST /meal-to-cart/plan` (`main.py:146-158`) -> `assistant.py:97-161`.
   - `assistant.py:124` calls `search_store_catalog(search_term, limit=2)` -> `GET /api/internal/products/search?q=<term>&limit=2` (`InternalCatalogueController.java:26-33`).
   - `ProductService.searchProducts` -> `ProductRepository.searchProducts` (`ProductRepository.java:16-27`) executes `LOWER(p.name) LIKE '%term%' OR LOWER(p.description) LIKE '%term%' OR LOWER(p.brand) LIKE '%term%'` with `PageRequest.of(0, 2)` (default DB PK order).
   - `assistant.py:125` blindly selects `catalog_items[0]`, and if `catalog_items` is empty (`assistant.py:127-143`), sets `price = 50.0`, `in_stock = True`, and `selected = True`!

3. **Checkout & Payment Flow:**
   - `CheckoutPage.jsx:88` -> `POST /api/orders` -> `OrderService.checkoutAndCreateOrder` (`OrderService.java:49-137`) validates stock, **deducts stock immediately**, creates `Order(PENDING_PAYMENT)` + `Payment(CREATED)` via `RazorpayService.createRazorpayOrder`, and clears the cart.
   - `CheckoutPage.jsx:156` -> `POST /api/payments/razorpay/verify` -> `OrderService.verifyPayment` (`OrderService.java:140-180`) verifies signature and sets `CONFIRMED` / `PaymentStatus.SUCCESS`.
   - `PaymentController.handleWebhook` (`PaymentController.java:43-118`) processes Razorpay `payment.captured` / `payment.failed` webhooks.

---

## 3. Complete Feature & Source Code Audit Matrix

Classification legend: **Fully implemented and verified** | **Partially implemented** | **Hardcoded or simulated** | **Missing** | **Broken** | **Unverified**

| Feature / Component | Classification | Evidence (File & Lines) | Audit Findings |
|---|---|---|---|
| Email/password register, login, `/me`, password change | **Fully implemented and verified** | `AuthController.java:19-49`, `AuthService.java:39-89,158-176`, `AuthServiceTest.java:65-146`, `LoginPage.jsx`, `RegisterPage.jsx`, `ProfilePage.jsx` | Tested by 5 unit tests (mocked repos); UI has demo credential buttons (`LoginPage.jsx:96-116`). Password min-length mismatch: register `@Size(min=6)` (`RegisterRequest.java:25`) vs change-password `@Size(min=8)` (`ChangePasswordRequest.java:14`). |
| Google OAuth 2.0 login | **Partially implemented** | `AuthService.java:91-156`, `AuthContext.jsx:62-72` | Backend verifies via Google `tokeninfo`, but **does not check `aud`** against `GOOGLE_CLIENT_ID`; frontend `LoginPage.jsx` has **no** Google Sign-In button/widget wired to `googleLogin()`. |
| Product catalogue, search, filter, pagination | **Partially implemented** | `ProductController.java:22-43`, `ProductService.java:23-42`, `ProductRepository.java:16-28`, `CataloguePage.jsx` | Works for valid params; invalid `sortBy` causes HTTP 500 (`ProductController.java:33`). `CataloguePage.jsx:61-63` does not auto-refetch on `minPrice`/`maxPrice` change unless "Apply Filter" is clicked. |
| Category listing | **Fully implemented and verified** | `CategoryController.java:17-28`, `V2__seed_initial_data.sql:9-17` | 8 categories seeded; read-only public endpoints work. |
| Product detail & customer reviews | **Fully implemented and verified** | `ReviewController.java:22-44`, `ReviewService.java:27-84`, `ProductDetailPage.jsx:24-75,256-329` | CRUD/upsert per `(user_id, product_id)` constraint; note `ProductDetailPage.jsx:66` prepends on resubmit instead of replacing existing user review in state until reload. |
| Shopping cart & stock checks | **Partially implemented** | `CartController.java:21-53`, `CartService.java:30-166`, `CartServiceTest.java:64-107`, `CartContext.jsx`, `CartDrawer.jsx` | 3 unit tests pass. Bug: `CartService.getCart` (`CartService.java:40-44`) is marked `@Transactional(readOnly = true)` but delegates to `getOrCreateCartForUser` which performs `cartRepository.save()` for new/missing carts. |
| Order placement, history & cancellation | **Partially implemented** | `OrderController.java:23-53`, `OrderService.java:48-259`, `OrderStatus.java:1-22`, `OrderServiceTest.java`, `OrderStatusTest.java`, `OrderHistoryPage.jsx` | 9 unit tests pass. `OrderService.checkoutAndCreateOrder` deducts stock before payment; `cancelOrder` restores stock; `OrderRepository` + `OrderService` enforce user ownership. However, `PAYMENT_FAILED` orders never restore deducted stock! |
| Razorpay payment verification & webhooks | **Broken** (Security) / **Partially implemented** | `PaymentController.java:34-118`, `RazorpayService.java:25-101`, `RazorpayServiceTest.java`, `CheckoutPage.jsx:78-177` | Live HMAC-SHA256 verification implemented, **but**: (1) webhook skips signature check if `X-Razorpay-Signature` header is omitted (`PaymentController.java:50`); (2) `verifyPayment` does not verify `request.razorpayOrderId == payment.gatewayOrderId` (`OrderService.java:155`); (3) `order_sim_*` + `"test_signature"` bypass works even with live keys (`RazorpayService.java:59`). |
| Shopping lists & 1-click reorder | **Fully implemented and verified** | `ShoppingListController.java:24-85`, `ShoppingListService.java:38-153`, `ShoppingListsPage.jsx` | Ownership enforced via `findByIdAndUserId`; note `ShoppingListsPage.jsx` lacks UI to add individual items to a list (only create/delete/transfer), though backend `POST /{id}/items` exists. |
| Admin dashboard (products, stock, orders, KPIs) | **Partially implemented** | `AdminController.java:44-168`, `AdminDashboardPage.jsx:1-400`, `App.jsx:52` | Product creation/stock update/order fulfillment work; **no frontend route guard** on `/admin`; `AdminController` lacks DTO validation (`@Valid`), allows negative stock/price, and has no UI for `PUT /admin/products/{id}` edit or `DELETE` deactivate. Sales analytics (`AdminController.java:45-66`) only returns 5 basic counts/sums—no popular products, no MBA metrics, no segmentation, no temporal stats (contradicting `README.md:62`). |
| Association-rule mining (FP-Growth / ECLAT) | **Missing** (in active code) / **Orphaned** | `ai-service/train.py:216-227`, `data/artifacts/rules_v1.json`, `data/artifacts/model_metadata.json` | Active code uses `LightFM` / `PurePythonWARPModel` (`train.py`). Old `rules_v1.json` (159 MB, 299,639 rules) is unused and tied to a deleted `ai-service/app/` package. |
| Cart / Product recommendation metrics | **Hardcoded or simulated** | `ai-service/recommend.py:252-293`, `RecommendationController.java:37-42,60-63`, `ProductDetailPage.jsx:245-249` | `support`, `confidence`, `lift` are hardcoded literals (`0.05/0.70/2.0` and `0.04/0.60/1.5`). `score` in cold-start/fallback is hardcoded `0.5`. |
| Personalized user recommendations (end-to-end) | **Broken** / **Partially implemented** | `ai-service/main.py:82-97`, `ai-service/recommend.py:156-212`, `RecommendationController.java` | FastAPI endpoint `/recommend/{user_id}` exists using LightFM + raw Instacart IDs, but Spring Boot has **no** controller/proxy route for it, and `user_id` is wrongly assumed to match DB `users.id`. |
| Dataset preprocessing & identity mapping | **Missing** | `ai-service/train.py:81-100`, `ai-service/recommend.py:152-154`, `scripts/download_kaggle_dataset.py:23` | `train.py` only merges and drops nulls (`dropna` on 3 cols); no duplicate/anomaly/invalid-record cleaning; no product or customer ID mapping; `download_kaggle_dataset.py` crashes with `ModuleNotFoundError: No module named 'app'`. |
| Customer segmentation & temporal analysis | **Missing** | — | Not implemented anywhere in backend, AI service, or frontend. |
| Business Value Score (profitability, stability, novelty, relevance) | **Missing** | — | Not implemented anywhere; no `cost_price`/margin schema or scoring logic exists. |
| AI shopping assistant & meal-to-cart planner | **Partially implemented** / **Broken** (matching) | `ai-service/assistant.py:26-242`, `ProductRepository.java:16-27`, `AiAssistantDrawer.jsx` | Only 3 hardcoded recipes in `RECIPES_DB`; unknown dishes fall back to 5 generic items; substring `LIKE '%term%'` causes wrong product matches (`salt` -> `Salted Butter`, `oil` -> `Potatoes`); unmatched items fabricate ₹50.00 in-stock entries. |
| AI service internal authentication | **Broken** | `ai-service/main.py:42-45` | `if x_internal_secret and ...` **permits requests when `X-Internal-Secret` is missing or empty**. |
| AI service test suite (`pytest`) | **Missing** | `pytest.ini:1-3` | `pytest.ini` configures `testpaths = ai-service/tests`, but `ai-service/tests/` does not exist (deleted in working tree). |
| Research dashboard & MBA comparison experiments | **Missing** | — | No traditional vs. enhanced MBA experimental harness, evaluation metrics, or research analytics UI exists. |

---

## 4. Detailed Findings on Preliminary Issues (Issues A–F)

### Issue A — Algorithm Mismatch
- **Verified:** `ai-service/train.py:12-18, 211-228` trains `LightFM(loss="warp")` (or `PurePythonWARPModel` from `ai-service/recommend.py:11-92`) on a user-item interaction `csr_matrix`. Neither `mlxtend`, FP-Growth, nor ECLAT appears anywhere in `ai-service/requirements.txt` or `ai-service/*.py`.
- **Additional Finding:** `data/artifacts/model_metadata.json` (`"algorithm": "FP-Growth"`, `"rules_generated": 299639`) and `data/artifacts/rules_v1.json` (159,013,387 bytes) are leftover artifacts from the prior `ai-service/app/` implementation (shown as deleted `D` in `git status`), completely disconnected from the current runtime (`ai-service/main.py` loads `ai-service/models/recommender.pkl`).
- **Resolution Direction:** Implement genuine FP-Growth (and/or ECLAT comparator) over preprocessed transaction baskets in `ai-service/`, while optionally retaining LightFM WARP strictly as an auxiliary personalization signal.

### Issue B — Hardcoded Association Metrics & Propagation Trace
- **Locations of Hardcoded/Fabricated Metrics:**
  1. `ai-service/recommend.py:180` (`recommend_for_user` cold-start): `"score": 0.5`.
  2. `ai-service/recommend.py:257-259` (`recommend_for_cart` / `recommend_for_product` using embedding cosine similarity): `"support": 0.05`, `"confidence": 0.70`, `"lift": 2.0`.
  3. `ai-service/recommend.py:285-288` (`_popular_fallback`): `"score": 0.5`, `"support": 0.04`, `"confidence": 0.60`, `"lift": 1.5`.
  4. `RecommendationController.java:61` (category fallback): `map.put("score", 0.5)`.
  5. `ai-service/assistant.py:127-128` (unmatched meal ingredient fallback): `price = 50.0`, `in_stock = True`.
- **Propagation Path:** `recommend.py` -> `main.py` (`/recommendations/product`, `/recommendations/cart`) -> `AiServiceProxy.java:58-80` -> `RecommendationController.java:37-40, 86-89` -> `ProductDetailPage.jsx:247` (`{rec.lift.toFixed(1)}x Lift`) and `CartDrawer.jsx:166-202`.

### Issue C — Dataset Limitations
- Verified exact metrics from `ai-service/dataset/` and `data/raw/` (byte-for-byte identical SHA-256): **300 orders**, **75 users**, **30 products**, **2,068 order-product rows**, **0 nulls**, **0 exact duplicate rows**.
- Missing attributes: no calendar timestamps, no order cancellation/return status, no unit prices, no wholesale cost prices, and no profit margins.
- Anomalies discovered: 74/75 `order_number == 1` rows have `days_since_prior_order` between 1 and 14; 253 items in `order_number == 1` have `reordered == 1`; one user's sequence starts at `order_number == 2` and runs to `5`.
- Legitimate MySQL database attributes available (`V1__init_schema.sql`): `orders.created_at`, `orders.order_status` (includes `CANCELLED`, `PAYMENT_FAILED`), `orders.total_amount`, `order_items.unit_price_snapshot`, `order_items.quantity`, `products.price`, `products.category_id`, `reviews.rating`. Cost price/profit margin still does not exist in `products` and will require an explicit schema extension (e.g., Flyway `V3` migration for `cost_price` or admin-configured margin category/product values) rather than silent fabrication. (Full details in [DATASET_AUDIT.md](./DATASET_AUDIT.md).)

### Issue D — Product & Customer Identity Mapping
- **Product IDs:** The 30 rows in `products.csv` (`product_id` 1..30) correspond conceptually 1-to-1 with the 30 seed products in `V2__seed_initial_data.sql` (`id` 1..30), **only** because this synthetic benchmark was generated to match the seed IDs—yet the product names differ (`"Organic Roma Tomatoes"` vs `"Fresh Red Tomatoes (Tamatar)"`, `"Russet Baking Potatoes"` vs `"Potatoes (Aloo)"`), and `data/artifacts/rules_v1.json` actually embedded the DB names (`"Fresh Red Tomatoes (Tamatar)"`) under IDs 1..30.
  - **Failure modes:** (1) Loading real Instacart Kaggle CSVs (`product_id` 1..49688) breaks all mappings completely (`1` = Chocolate Sandwich Cookies in Instacart vs Fresh Red Tomatoes in SmartGrocery); (2) Admin-added products (`id > 30`) have zero coverage; (3) `recommend.py` does not check MySQL `active` or `stock_quantity` before recommending.
- **Customer IDs:** Instacart `orders.csv` `user_id` 1..75 are anonymous dataset shoppers. MySQL `users.id` has `1 = Admin User` (`admin@smartgrocery.com`) and `2 = Rahul Sharma` (`customer@smartgrocery.com`). Treating `users.id == orders.user_id` assigns synthetic shopper #1's historical baskets to the Admin user and shopper #2's baskets to Rahul Sharma, and cold-starts all new users `id >= 3` onto unmapped IDs.
- **Recommended Strategy:** Introduce an explicit `product_identity_mapping` artifact/table (mapping external `source_product_id` -> `db_product_id` via normalized name/category/manual override with explicit `unmapped` handling) and **decouple** historical dataset `user_id` from application `users.id` (use live MySQL `orders` for app user segmentation/personalization, and map cold-start/historical users to behavioral segments rather than raw ID equality).

### Issue E — Internal API & Application Security
- Verified in `ai-service/main.py:42-45` (`if x_internal_secret and ...`), `PaymentController.java:50-56` (optional webhook signature), `OrderService.java:155`, `AuthService.java:95-110`, `application.properties:15-20`, `application-dev.properties:4`, and `frontend/.env.example:2`. (Full audit in [SECURITY_AUDIT.md](./SECURITY_AUDIT.md).)

### Issue F — AI Meal Planner Ingredient Matching
- **Root Cause 1 (`ProductRepository.java:16-27`):** `searchProducts` runs `LOWER(p.name) LIKE '%term%' OR LOWER(p.description) LIKE '%term%' OR LOWER(p.brand) LIKE '%term%'`. Because `InternalCatalogueController.java:31` passes `PageRequest.of(0, limit)` with no relevance sorting, results return in ascending `products.id` order:
  - Query `"salt"` matches `id=10` (`"Salted Butter"`, substring `"salt"` in `"Salted"`) **before** `id=23` (`"Iodized Crystal Salt"`).
  - Query `"oil"` matches `id=8` (`"Potatoes (Aloo)"`, description `"High quality table potatoes for boiling and frying."` contains `"oil"` in `"b-oil-ing"`) **before** `id=26` (`"Refined Sunflower Oil"`).
  - Any future non-food item (e.g., dish soap, foil, paper towels) containing `"oil"` (`"f-oil"`), `"salt"`, etc. would likewise match cooking ingredients because there is **no category allowlist or food/non-food validation**.
- **Root Cause 2 (`assistant.py:124-145`):** Takes `catalog_items[0]` unconditionally with zero token/word-boundary/category scoring, and on empty results (`matched_product is None`) fabricates `price = 50.0`, `in_stock = True`, `selected = True`.
- **Root Cause 3 (`assistant.py:97-118`):** Only 3 dishes exist in `RECIPES_DB`; unknown dishes fall back to `[first_word, onion, tomato, oil, garlic]`, ignoring `self.llm` completely for recipe decomposition.
- **Proposed Fix:** Implement weighted token/word-boundary matching over product `name` (never raw substring on `description`), enforce ingredient-type to DB `category` compatibility validation (plus non-food exclusion), use LLM structured JSON decomposition with schema validation for unknown dishes, and mark unmatched ingredients as `matchedProduct: null, selected: false, inStock: false, pricePerPack: 0.0` (never fabricating price/stock).

---

## 5. Baseline Validation Results

| Check | Command | Outcome | Scope & Notes |
|---|---|---|---|
| Backend Compilation & Tests | `mvn -f backend/pom.xml test` | **PASS (20/20)** | `AuthServiceTest` (5), `CartServiceTest` (3), `OrderServiceTest` (3), `OrderStatusTest` (6), `RazorpayServiceTest` (3). All service tests use Mockito mocks; **0** Spring MVC / Security integration tests (`@SpringBootTest` / `MockMvc`). |
| Frontend Production Build | `npm --prefix frontend run build` | **PASS** | Vite 5.4.21 transformed 1,586 modules in 10.12s (`dist/assets/index-fIoDNrs5.js` 353.08 kB). No automated frontend tests exist. |
| Python Syntax Check | `py_compile` on `ai-service/{main,train,recommend,assistant}.py` & `scripts/download_kaggle_dataset.py` | **PASS (5/5)** | Syntax compiles on Python 3.11.9, but runtime imports fail. |
| Python Runtime & `pytest` | Import check + `ai-service/venv` inspection | **BLOCKED / FAIL** | `ai-service/venv` references missing `C:\Users\ASUS\...\Python313\python.exe` and contains only `pip`. System Python 3.11.9 & 3.13.12 lack `fastapi`, `uvicorn`, `pydantic`, `python-dotenv`, `mlxtend`, `langchain*`, `pytest`. `ai-service/tests/` directory does not exist (`pytest.ini` points to missing path). |
| Local MySQL Connectivity | `Test-NetConnection localhost -Port 3306` | **REACHABLE** | TCP port 3306 is listening; Flyway schema consistency against live DB was not executed during Phase 1 read-only audit. |

---

## 6. Outstanding Blockers

1. **Broken Python Virtual Environment (`ai-service/venv`):** Created on another user profile (`C:\Users\ASUS\...`) and contains only `pip`. Needs clean recreation on Python 3.11/3.13 with `requirements.txt` + `mlxtend` + `pytest` in Phase 2.
2. **Deleted `ai-service/tests/` & `ai-service/app/`:** `pytest.ini` and `scripts/download_kaggle_dataset.py` reference deleted paths; automated Python test coverage is currently 0%.
3. **Lack of Real Profit Margin / Cost Price Data:** `products` table and Instacart CSVs have no wholesale `cost_price` or margin field; requires an explicit schema addition (and transparent documentation of any derived/admin-entered cost assumptions) in Phase 6.
4. **Small Synthetic Dataset (300 orders / 30 products):** Sufficient for pipeline verification and unit tests, but statistically narrow for research-grade MBA comparisons unless supplemented with the full/sampled Kaggle Instacart dataset and/or verified live DB transactions.

---

## 7. Phase 6 Resolution Addendum (Enhanced MBA & BVS)
- **Cost & Margin Provenance Resolved (`SYNTHETIC_DEMO` / `UNAVAILABLE`):** Phase 6 [profitability.py](../ai-service/enhanced_mba/profitability.py) computes normalized gross profit (`log1p` + 95th percentile cap) and margin ratios strictly from seeded `SYNTHETIC_DEMO` / `ACTUAL` catalogue values while redacting all wholesale costs and margin figures from public/customer endpoints ([RecommendationController.java](../backend/src/main/java/com/smartgrocery/recommendation/RecommendationController.java), `@JsonInclude(NON_NULL)` on `ProductDto`). Legacy Dataset A honestly sets profitability & stability to `UNAVAILABLE`.
- **Scoring & Explainability Gaps Resolved:** Implemented bounded 6-component BVS (`A, R, P, S, N, T`), missing-component renormalization, cold-start contextual fallback, internal `6,096 / 1,524` chronological sub-validation, preliminary ablation, weight sensitivity analysis, `56/56` Python tests, `51/51` Spring Boot tests, and the interactive [AdminBVSInspector.jsx](../frontend/src/components/AdminBVSInspector.jsx) panel. Remaining unresolved operational blockers: local MySQL `dev` credentials, genuine `Dataset B` CSV download, authenticated admin browser session, and independent SVG aesthetic review.

---

## 8. Phase 7 Storefront UX & Visual Audit Resolution Addendum
- **Resolved Storefront UX & Responsiveness Defects:** Fixed mobile `390x844` `32px` navbar overflow, added collapsible filters on `<lg`, eliminated Lift-badge vs SVG SKU-pill overlaps across all 180 upgraded studio packshots (`upgrade_phase7_imagery.py`) + bespoke hero artwork (`basketiq-hero-editorial.jpg`), replaced hardcoded `/checkout` placeholder data & native browser alerts, fixed guest `/api/auth/me` HTTP 500 -> HTTP `401`, removed duplicate AI FAB overlaps, and added accessible `"Why this?"` explanation popovers (`RecommendationExplainPopover.jsx`). Remaining unresolved blockers: MySQL `dev` credentials, genuine `Dataset B` CSVs, authenticated admin browser walkthrough, and formal human aesthetic/WCAG audit.

---

## 9. Phase 9 Retail Intelligence Dashboard & Scientific Held-Out Evaluation Addendum
- **Frozen Held-Out Evaluation & Leakage Audit Completed:** Pre-test SHA-256 protocol freeze (`4e3fb4b24d4f5c10502df7fde3ea3311cc335e6bc8d260d4c81aee4df618574e`) verified `0` overlapping orders across `7,620` train / `1,905` held-out synthetic orders (`1,761` eligible multi-item contexts, `697` unique customers) and `225` train / `75` legacy orders. Single-shot held-out evaluation ran cleanly without contaminating Phase 6 validation splits.
- **Honest Scientific Conclusions Established:** Customer-cluster bootstrap (`B=2,000, seed=20261126`) showed `enhanced_balanced_0.005` `HR@5 = 0.3027` vs `traditional_0.005` `0.2873` (`+5.34%`, `p = 0.0570` NS at α=0.05) and `NDCG@5 = 0.1848` vs `0.1763` (`+4.80%`, `p = 0.1464` NS), alongside statistically significant improvements in simulated margin proxy (`26.78%` vs `25.32%` covered, `+1.46 pp`, `p = 0.0005`), novelty (`+3.15%`, `p = 0.0005`), and `association_plus_stability_0.005` `HR@5` (`0.3123`, `p = 0.0005`). All 4 Enhanced BVS weight profiles trace the non-dominated Pareto frontier.
- **Retail Intelligence Dashboard & Authenticated Browser Verification Completed:** Transformed `/admin` into an authoritative light-mode research & analytics console (`Overview`, `Data & Split Pipeline`, `Association Mining & Hyperedge Network`, `Customer Intelligence`, `Temporal Heatmap`, `Interactive BVS Simulator`, `Research Evaluation & CIs/Pareto`, `Assistant Telemetry`, operational `Products`/`Orders`, and 15-slide `PresentationModeModal`) verified live across `Journeys A–L` using an isolated `@Profile("test")` H2 instance (`81/81` Python pytest, `59/59` Maven JUnit, `1,603`-module Vite build, `0` console errors, `0` secret hits). Remaining deferred items (Phase 10+): genuine `Dataset B` download (awaiting owner approval), MySQL `dev` schema dry-run, post-fix live Gemini meal/budget rerun, and formal WCAG/automated frontend tests.
