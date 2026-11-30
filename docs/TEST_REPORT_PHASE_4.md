# BasketIQ — Phase 4 Verification & Test Report

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**, KL University CSE-1, Batch 95, `DSCI-07`)  
**Scope Verified:** `ai-service/mining/`, `scripts/run_phase4_mining.py`, FastAPI `/mining/*`, Spring Boot `RecommendationController` & `AdminController`, Frontend `ProductDetailPage.jsx`, `CartDrawer.jsx`, `AdminRuleInspector.jsx`.

---

## 1. Automated Test & Build Summary

| Layer | Command | Result | Details |
| --- | --- | --- | --- |
| **Phase 4 Mining & Sensitivity Runner** | `ai-service/.venv/Scripts/python.exe scripts/run_phase4_mining.py --repetitions 3` | **PASSED** (Exit 0) | Hand fixture (`7` itemsets, parity true), `basketiq_synthetic` (`272` itemsets, `164` rules, parity true, 20 sensitivity configs), `legacy_instacart` (`492` itemsets, `1,238` rules, parity true, 20 sensitivity configs) |
| **Python Unit, Parity & API Suite** | `ai-service/.venv/Scripts/python.exe -m pytest -v` | **35 PASSED, 0 FAILED** (`9.90s`) | Includes 14 new Phase 4 tests (`test_phase4_mining.py`: fixture math, empty/single-item/triple edge cases, perfect/indep/negative/asymmetric metrics, ECLAT TID-sets, leakage exclusion, schema/corruption rejection, RuleIndex/MBA service, `/mining/*` auth & validation) + 21 Phase 2/3 tests |
| **Backend Spring Boot Suite** | `mvn -f backend/pom.xml test` | **46 PASSED, 0 FAILED, 0 ERRORS** (`52.171s`) | Includes 3 new Phase 4 tests (`Phase4RecommendationAndMiningTest`: active SKU rule resolution, inactive filtering, AI-unavailable honest fallback, cart self-item exclusion, `/api/admin/mining/*` RBAC) + 43 Phase 1–3 tests |
| **Frontend Production Build** | `npm --prefix frontend run build` | **PASSED** (`10.34s`) | `1590 modules transformed`; bundle secret scan returned `0` hits |

---

## 2. Dependency Integrity Check

- Installed `mlxtend==0.25.0` into `ai-service/.venv` with zero core upgrades (`pandas==3.1.1`, `numpy==2.4.6`, `scipy==1.17.1`, `scikit-learn==1.9.1`).
- Executed `pip check`: `No broken requirements found.`
- Updated `ai-service/requirements.txt` cleanly.

---

## 3. End-to-End Live Browser Verification (Isolated H2 `test` + FastAPI `:8000` + Vite `:5173`)

Temporary dev servers were started against isolated H2 (`--app.catalogue.seed-on-startup=true`, test secret) and stopped afterwards (`PORTS_FREE` verified):
- **Console & HTTP Statuses (`1366x768` & `1920x1080`):** `0` console errors, `0` `4xx`/`5xx` API responses, zero horizontal overflow (`1358.4 <= 1366` and `1912 <= 1920`).
- **Live Product Detail Association Rules (`/products/129`, `BIQ-129` Active Lemon Dishwashing Liquid):**
  - Rendered `"Frequently Bought Together"` (`Derived from verified FP-Growth association rules on simulated BasketIQ training baskets`) with 4 genuine discovered rules: `2.43x Lift · 36% Conf` (Kitchen Scrub Pads), `4.17x Lift · 34% Conf` (Active Clean Detergent), `3.22x Lift · 28% Conf` (Front Load Liquid Detergent), and `5.00x Lift · 28% Conf` (Toilet Bowl Cleaner), complete with transparent synthetic provenance descriptions.
- **Cart Drawer Live Association Rules (`/register` + Add to Cart):**
  - `"Frequently bought with these items"` rendered 3 cart association recommendations (`POST /api/recommendations/cart` HTTP 200) displaying `36% conf · 2.43x lift`, `34% conf · 4.17x lift`, and `28% conf · 3.22x lift`.
- **Admin Inspector (`AdminRuleInspector.jsx`):**
  - Integrated under `/admin` (`Association Rules (Phase 4)` tab) with dataset, algorithm, sort, search, pagination, and `/api/admin/mining/{metadata,rules}` `ROLE_ADMIN` RBAC tests (`Phase4RecommendationAndMiningTest`). Note: live browser interactive click-through of `/admin` rule inspector tab was not run separately because H2 `test` profile creates shopper registrations (`ROLE_USER`), while admin RBAC & payload mapping are verified by `MockMvc` in `Phase4RecommendationAndMiningTest`.

