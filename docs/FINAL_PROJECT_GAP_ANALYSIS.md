# BasketIQ — Final Project Gap Analysis (Source-Code-Backed)

**Project:** Market-Basket Analysis and Association-Rule Mining (KL University — CSE-1, Batch 95, Use Case DSCI-07)  
**Guide:** Dr. Burra Lakshmi Ramani  
**Audit Date:** 2026-11-27

---

## 1. Verified Baseline (No Further Core Work Needed)

- **Storefront & Research Separation:** `80` `storefrontVisible` SKUs (`80/80` WebP, `10/10` WebP category thumbnails) while all `180` research SKUs, historical orders, and frozen research artifacts (`basketiq_synthetic`, `legacy_instacart`, `uci_online_retail_ii`) remain intact.
- **Recommendation Correctness:** Genuine FP-Growth (`mlxtend`) and ECLAT parity, exact support/confidence/lift, 6-component BVS (`A, R, P, S, N, T`) with proportional missing-component renormalization, active/in-stock/hidden-SKU filtering, and `"Why this?"` explainability.
  - **164-rule configuration (`min_support=0.01`):** `164/164` (**100.0%**) covered by the 80-SKU storefront.
  - **526-rule configuration (`min_support=0.005`):** `349/526` (**66.3%**) full rules covered (`522/526` partial overlap; `64/80` storefront SKUs have active outgoing rules).
- **Automated Regression & Build:** `96/96` Python `pytest` + `65/65` Java `mvn test` (**161/161** passing) + Vite production build (`1,605` modules) + `28/28` offline snapshots.

---

## 2. Confirmed Remaining Gaps (Classified P0–P3)

### GAP-1 [P0 — Mandatory Academic Functionality]: Live Customer Intelligence Disconnect
- **Evidence:** `RecommendationController.java:216` sends `"customerId": "app_user:<id>"` to `ai-service /enhanced-mba/recommend`. However, `ai-service/enhanced_mba/service.py:262-265` only looks up `customer_id` in precomputed static `bundle["profiles_by_cid"]`, which contains only offline synthetic/legacy IDs (`syn_cust_*`, `legacy_*`).
- **Impact:**
  1. A newly registered user who completes real orders gets `historyTier = "NO_HISTORY"` in `/api/recommendations/personalized` and `/products/{id}`.
  2. Two real customers with different completed order histories receive **identical** BVS rankings for the same basket.
  3. Live `customerRelevance (R)` and personal `novelty (N)` only work for precomputed synthetic archetypes, not live shoppers.

### GAP-2 [P1 — Mandatory Application Integration]: Missing Operational Model Refresh Workflow
- **Evidence:** No endpoint in `AdminController.java` or `ai-service/main.py` exists to pull newly completed live orders from `/api/internal/analytics/orders` and refresh operational (non-frozen) customer affinities, rules, stability, and BVS artifacts.
- **Impact:** Completed live storefront transactions cannot update operational association rules or customer segments without manual offline scripts, and any refresh must be strictly isolated (`data/artifacts/operational/`) so frozen Phase 9 research artifacts are never overwritten.

### GAP-3 [P1 — Mandatory Application Integration]: Unverified Live MySQL `dev` Schema & Persistence
- **Evidence:** `MySQL80` and `MYSQL94` Windows services are running locally, and `application-dev.properties` configures `jdbc:mysql://localhost:3306/smart_grocery` with `spring.flyway.enabled=true` and `ddl-auto=validate`. However, all live stack runs and browser verifications were executed on the H2 in-memory `test` profile; `SPRING_DATASOURCE_PASSWORD` and MySQL schema `smart_grocery` persistence after restart have **not** been tested.
- **Impact:** Flyway `V1`–`V4` execution on MySQL 8/9 and cross-restart persistence of registrations, orders, inventory, and `storefront_visible` remain `IMPLEMENTED BUT UNVERIFIED`.

### GAP-4 [P2 — Quality & Reliability]: Live Gemini Assistant Post-Fix Smoke Verification
- **Evidence:** `start_basketiq_local.ps1` runs `ai-service` in mock mode by default (`0` paid API calls), and during browser verification `POST /api/ai/assistant/message` gracefully fell back to Mock Demo Mode. Live Gemini API verification of post-Phase-8 meal/budget flows remains deferred unless owner authorizes a live Gemini check.

### GAP-5 [P3 — Optional Future Enhancements]:
- Splitting the `540.5 kB` Vite JS bundle into route-level lazy chunks (`React.lazy`) to eliminate the Vite chunk-size advisory.
- Adding scheduled background operational model refresh (`cron`/task) after MySQL persistence is verified.
