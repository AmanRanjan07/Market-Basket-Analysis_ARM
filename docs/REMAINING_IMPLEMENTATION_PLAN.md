# BasketIQ — Remaining Implementation Plan (Pending Owner Approval)

**Scope:** Address only the 3 verified gaps (`GAP-1`, `GAP-2`, `GAP-3`) without disturbing the 80-product storefront, 180-product research catalogue, 161 passing tests, or frozen scientific artifacts.

---

## Step 1 — P0: Dynamic Live Customer Intelligence (`GAP-1`)

**Goal:** Ensure newly registered `app_user:<id>` customers who complete purchases dynamically update their behavioral features, `customerRelevance (R)`, `novelty (N)`, and personalized BVS rankings.

1. **Spring Boot (`RecommendationController.java`):**
   - When `principal != null`, query the user's completed orders (`OrderRepository`, excluding `CANCELLED`, `PAYMENT_FAILED`, `PENDING_PAYMENT`) and build a lightweight `liveCustomerHistory` summary (`eligibleOrdersCount`, `skuCounts`, `categoryCounts`, `lastOrderAt`, `totalSpend`) inside `buildEnhancedRequestPayload(...)`.
2. **FastAPI (`ai-service/enhanced_mba/service.py` & `schemas.py`):**
   - Accept optional `liveCustomerHistory` on `/enhanced-mba/recommend`.
   - If `customer_id` is not in static `bundle["profiles_by_cid"]` and `liveCustomerHistory` has `eligibleOrdersCount > 0`, dynamically synthesize `customer_profile`, `customer_prod_affinities`, `customer_cat_affinities`, and `historyTier` (`LIMITED_HISTORY` for 1–4 orders, `ESTABLISHED_HISTORY` for 5+ orders) in memory using the exact same `customer_relevance.py` and `novelty.py` formulas.
3. **Verification:**
   - Add pytest + Spring Boot tests proving two `app_user` accounts with different completed orders receive different `R`, `N`, `historyTier`, and BVS rankings for the same basket, while `NO_HISTORY` cold-start remains unchanged.

---

## Step 2 — P1: Controlled Operational Model Refresh (`GAP-2`)

**Goal:** Allow an authorized admin to refresh operational recommendation artifacts from new completed transactions without touching frozen Phase 9 research artifacts.

1. **FastAPI (`ai-service/main.py` & `enhanced_mba/service.py`):**
   - Add `POST /operational/refresh` (protected by `X-Internal-Secret`) that fetches completed orders from `/api/internal/analytics/orders`, combines them with the operational baseline, re-runs preprocessing + FP-Growth/ECLAT + RFM/K-Means + temporal + BVS tables, and writes exclusively to `data/artifacts/operational/` (never `data/artifacts/phase4..9/`).
   - Add `useOperational` / automatic fallback in `enhanced_mba/service.py` when operational artifacts exist, while keeping research `/analytics/*` endpoints pinned to frozen artifacts.
2. **Spring Boot & Admin UI:**
   - Expose `POST /api/admin/models/refresh` (`@PreAuthorize("hasRole('ADMIN')")`) in `AdminController.java` and add a `"Refresh Operational Models"` button + status readout in `AdminDashboardPage.jsx`.

---

## Step 3 — P1: Live MySQL Schema & Persistence Verification (`GAP-3`)

**Goal:** Verify Flyway `V1`–`V4` and end-to-end persistence against local MySQL (`MySQL80` / `MYSQL94`) in `dev` profile.

1. **Owner Action Needed:** Provide or set local `SPRING_DATASOURCE_USERNAME` / `SPRING_DATASOURCE_PASSWORD` environment variables (never committed or printed) for `localhost:3306`.
2. **Execution:** Boot backend with `SPRING_PROFILES_ACTIVE=dev`, confirm Flyway applies `V1`–`V4` cleanly, run an API smoke test (register, add to cart, checkout, verify `storefront_visible`, restart backend, and confirm order/user/stock persistence).

---

## Step 4 — P2: Optional Live Gemini Check & Final Sign-off

- Optionally run 1–2 authorized live Gemini assistant checks if owner requests it (`GAP-4`), then run final regression suite + build before creating the submission ZIP.
