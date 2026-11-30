# BasketIQ — End-to-End Implementation Roadmap (DSCI-07)

**Product Identity:** BasketIQ (*Smarter baskets. Better decisions.*)  
**Official Academic Title:** Market-Basket Analysis and Association-Rule Mining (KL University — CSE-1, Batch 95, Use Case DSCI-07)

---

## Phase 1 — Comprehensive Audit *(Completed)*
- Audited frontend, backend, AI service, datasets, migrations, and security baseline.
- Verified Issues A–F and documented baseline findings.

## Phase 2 — Foundation, Security Hardening, and Brand Identity *(Completed)*
- Established **BasketIQ** brand identity, SVG brand mark, light-mode design tokens (`#10271F`, `#A3E635`, `#FAFAF5`, `#18201B`), and `Intl.NumberFormat('en-IN')` INR currency formatting.
- Documented permanent vision ([BASKETIQ_PROJECT_VISION.md](./BASKETIQ_PROJECT_VISION.md)), design system ([BASKETIQ_DESIGN_SYSTEM.md](./BASKETIQ_DESIGN_SYSTEM.md)), and catalogue transformation plan ([RETAIL_CATALOGUE_STRATEGY.md](./RETAIL_CATALOGUE_STRATEGY.md)).
- Restored Python 3.11.9 `.venv` and `ai-service/tests/` (`pytest`), disabled automatic untrusted pickle deserialization, and removed hardcoded fake MBA metrics and invented ₹50.00 meal-planner placeholders.
- Remediated `SEC-01`–`SEC-08` and foundational backend/frontend bugs (`39/39` backend tests, `13/13` Python tests, Vite production build passing).

## Phase 3 — Retail Catalogue and Data Engineering *(Completed)*
- Executed additive Flyway `V3` migration expanding into the 10-category, 180-SKU BasketIQ Indian supermarket catalogue (`BIQ-001`..`BIQ-180`, 190 local 400×400 SVG assets + manifest) with INR `price` and `SYNTHETIC_DEMO` `cost_price` while preserving `1..30` legacy rows (`LEG-001`..`LEG-030`, `active=false`).
- Implemented `product_external_mapping`, strict canonical product/customer namespaces (`instacart_legacy:*`, `basketiq_synthetic:*`, `basketiq:*`, `app_user:<id>`), and the zero-PII internal analytics bridge (`/api/internal/analytics/{catalogue,orders,mappings}`).
- Built deterministic preprocessing (`ai-service/pipeline/`): schema validation, duplicate removal, invalid record quarantine, `CANCELLED`/`PAYMENT_FAILED` exclusion (`475` non-completed synthetic orders excluded), `Asia/Kolkata` temporal derivation, leakage-free train/test splits (`225/75` Legacy A, `7,620/1,905` Synthetic C), and repaired `scripts/download_kaggle_dataset.py`.

## Phase 4 — Association-Rule Mining Engine *(Completed)*
- Implemented genuine **FP-Growth** (`mlxtend==0.25.0`, sparse CSR) and independent vertical TID-set **ECLAT** comparator in `ai-service/mining/`, verified against hand-calculated fixtures and parity checks (`272` itemsets & `164` rules on `basketiq_synthetic`; `492` itemsets & `1,238` rules on `legacy_instacart`).
- Computed exact `support`, `confidence`, `lift`, `leverage`, and safe infinite `conviction` into versioned schema `4.0.0` JSON artifacts (`data/artifacts/phase4/`), with `RuleIndex`, `TraditionalMBAService`, `/mining/*` FastAPI routes, `/api/recommendations/*` SKU integration, and projector-friendly `AdminRuleInspector.jsx`.
- Executed 3-repetition benchmarks and training-only 5×4 support×confidence sensitivity sweeps (`scripts/run_phase4_mining.py`). Retained legacy LightFM strictly outside active association-rule generation.

## Phase 5 — Customer and Temporal Intelligence *(Completed)*
- Built `ai-service/intelligence/` training-only customer profiling (`954` synthetic train customers, `75` legacy train customers), percentile RFM segmentation (`7` tiers + explicit `PARTIAL_RF_BEHAVIOURAL` fallback), and reproducible `KMeans` (`K=2..8`, Silhouette/Davies-Bouldin/Calinski-Harabasz/ARI stability, JSON centroid reconstruction parity `100%`).
- Implemented customer product/category/segment affinities, bounded `[0, 1]` relevance feature vectors, `NO_HISTORY`/`LIMITED_HISTORY`/`ESTABLISHED_HISTORY` cold-start handling, `Asia/Kolkata` temporal product affinities & contextual Phase 4 rule metrics, and internal `0.01` vs `0.005` coverage validation.
- Integrated `/intelligence/*`, `/api/intelligence/me`, `/api/admin/intelligence/*`, and projector-friendly `AdminCustomerIntelligence.jsx` (`51/51` Python tests, `48/48` Spring Boot tests, Vite build passed).

## Phase 6 — Enhanced MBA & Business Value Score (BVS) Engine *(Completed)*
- Implemented modular 6-component scoring package `ai-service/enhanced_mba/` (`A, R, P, S, N, T`), missing-component convex weight renormalization, deterministic candidate/tie-break ranking, customer-safe vs admin explainability, and schema `6.0.0` versioned JSON artifacts (`1.407 ms` warmed median query latency).
- Executed zero-leakage internal sub-validation (`6,096` sub-train / `1,524` sub-val orders across `0.01` & `0.005`), preliminary component ablation (`A+S` highest `HR@5 = 0.2780`), and 4-profile sensitivity analysis while preserving `1,905` synthetic and `75` legacy held-out test orders untouched.
- Integrated FastAPI `/enhanced-mba/*`, Spring Boot public/personalized/admin endpoints with strict cost isolation, `AdminBVSInspector.jsx`, minimal storefront recommendation badges, `56/56` Python tests, `51/51` Java tests, and `25` Phase 6 documentation deliverables.

## Phase 7 — Premium BasketIQ Storefront and Recommendation Integration *(Completed)*
- Established cohesive design tokens (`index.css`, `tailwind.config.js`), refined `BrandLogo.jsx`, bespoke `1200x896` hero editorial visual (`basketiq-hero-editorial.jpg`), and upgraded all `180` product SVGs + `10` category SVGs (`26` silhouettes, zero SKU/metric overlays, `191/191` XML-clean).
- Redesigned `Navbar.jsx` (debounced `260ms` search suggestions, `0px` mobile overflow), `HomePage.jsx`, `CataloguePage.jsx` (collapsible `<lg` filters), `ProductCard.jsx`, `ProductDetailPage.jsx`, `RecommendationExplainPopover.jsx` (`"Why this?"`), `CartDrawer.jsx`, `ShoppingListsPage.jsx`, `CheckoutPage.jsx` (`simulationMode` fix), `OrderHistoryPage.jsx`, `ProfilePage.jsx`, `LoginPage.jsx`, `RegisterPage.jsx`, and `AuthController.java` (`401` guard on `/me`).
- Verified across `390x844`, `768x1024`, `1366x768`, `1920x1080`, Journeys A–D live in browser, `56/56` Python tests, `52/52` Spring Boot tests, and `1,593`-module Vite build.

## Phase 8 — Intelligent Shopping Assistant *(Completed)*
- Replaced substring-only assistant matching with `ai-service/assistant_engine/` featuring Indian grocery synonym normalization, explicit non-equivalence & food-safety/dietary guards, `Decimal` unit/pack math, checkout-aligned (`₹40` delivery `< ₹500`) strict/flexible budget optimizer, allowlisted tools, prompt-injection defense, bounded cross-user isolated multi-turn sessions, and separated Phase 6 Enhanced MBA **"Optional Smart Basket Additions"** with `"Why this?"` explanations.
- Upgraded Spring Boot boundary (`AiController.java`, `AiServiceProxy.java`, `InternalCatalogueController.java`, `ProductService.java`, `CartService.java`) with public/AI `costPrice` redaction, `/api/internal/products/catalogue`, server-derived session scopes, and live stock/price revalidation + idempotent `/api/ai/assistant/proposal/confirm`.

## Phase 9 & 9.1 — Retail Intelligence Dashboard & External UCI Validation *(Completed)*
- Built `/admin` 10-workspace Retail Intelligence Dashboard (`AdminDashboardPage.jsx`) with 15-slide `PresentationModeModal`, dataset switching across Synthetic C, Legacy A, and genuine **UCI Online Retail II** (`31,612` train / `7,904` held-out orders), honest negative-finding disclosure (`Trad HR@5 0.0634` vs `Balanced 0.0611`, `p=0.041`), and frozen SHA-256 research protocols.

## Phase 9.2, 10, 10.1, 10.2 & Strategy B — Curated 80-SKU Storefront & Blender 3D Imagery *(Completed)*
- Implemented hardened offline projector mode (`offlineFallback.js`, `__BASKETIQ_OFFLINE_ADMIN__`, `28/28` cached snapshots), Windows/Linux startup & shutdown scripts (`start_basketiq_local.*` / `stop_basketiq_local.*`), and `AdminController.getAllOrders` `@Transactional` fix.
- Executed Strategy B curation (`storefrontVisible` via Flyway `V4`), retaining **80** storefront SKUs (`164/164` 0.01-support rules, `349/526` 0.005-support rules, `9/9` curated veg dishes) while preserving all **180** research SKUs.
- Completed **80/80** storefront WebPs (`29` AI-generated + `51` locally rendered Blender 4.2 Cycles CPU 3D packaging assets) and **10/10** WebP category thumbnails (`161/161` automated tests passing).

## Remaining Closure Work (Pending Approval — See `docs/REMAINING_IMPLEMENTATION_PLAN.md`)
- **P0 (`GAP-1`):** Dynamic live customer intelligence (`app_user:<id>` live order history -> real-time `customerRelevance` & personal `novelty` in `enhanced_mba`).
- **P1 (`GAP-2`):** Operational model refresh endpoint/workflow (`data/artifacts/operational/`) isolated from frozen research artifacts.
- **P1 (`GAP-3`):** Live MySQL `dev` profile Flyway `V1`–`V4` & restart persistence verification (requires owner MySQL credentials).
- Overhauled `AiAssistantDrawer.jsx` + modular `assistant/*` UI with ARIA dialog accessibility, Escape dismissal, scroll lock, focus restoration, 5 interactive prompt pills, comparison tables, `"Why this?"` disclosures, and 2-step basket confirmation.
- Verified with `69/69` Python tests (`precision=1.0`, `recall=1.0`, `complianceRate=1.0` on offline evaluation fixtures), `56/56` Maven Spring Boot tests, `1,596`-module Vite build, live mock-mode Playwright journeys (`A–H`), and Phase 8.1 max-3 controlled live Gemini API verification (`gemini-2.5-flash-lite`, Test C end-to-end live `providerMode="gemini"` pass + `docs/verification/phase8-live/` screenshots). *(Phase 9 untouched.)*

## Phase 9 — Retail Intelligence and Research Dashboard *(Completed)*
- Executed pre-test leakage audit (`audit_status=PASSED`) and locked frozen experimental protocol (`4e3fb4b24d4f5c10...`) prior to evaluating single-shot held-out splits (`1,905` synthetic / `75` legacy baskets).
- Computed frozen `Precision@K`, `Recall@K`, `HitRate@K`, `NDCG@K`, `MRR`, simulated margin proxy, novelty, stability, SKU coverage, 8-variant ablation, 4-profile sensitivity, `B=2,000` customer-cluster bootstrap CIs (`p=0.0570` / `0.1464` / `0.0005`), and multi-objective Pareto frontier (`ai-service/research_eval/`).
- Built protected Spring Boot `/api/admin/analytics/*` RBAC proxy (`AdminAnalyticsController.java`, `AiServiceProxy.java`) + isolated `@Profile("test")` `TestAdminInitializer.java`, FastAPI `/analytics/*` endpoints with formula-safe CSV/JSON exports, and overhauled `/admin` into a 10-workspace light-mode **Retail Intelligence Dashboard** + 15-slide `PresentationModeModal`.
- Verified with `81/81` Python `pytest`, `59/59` Spring Boot `mvn test`, `1,603`-module Vite build (`0` secret hits), and authenticated `ROLE_ADMIN` Playwright verification (`Journeys A–L` + `14` PNGs in `docs/verification/phase9/`). *(Phase 10 untouched.)*

## Phase 9.1 — External Real-World UCI Online Retail II Validation *(Completed)*
- Acquired official **UCI Online Retail II** (`ID=502`, CC BY 4.0, DOI `10.24432/C5CG6D`, `online_retail_II.xlsx` SHA-256 `bcbe73b35f5b...`) under `data/external/uci_online_retail_ii/` via `scripts/acquire_uci_online_retail_ii.py`.
- Built zero-dependency O(1)-memory OOXML streaming reader & preprocessing (`ai-service/external_eval/`) reconciling all `1,067,371` raw lines (`19,494` `C`-cancelled, `3,457` nonpositive qty, `2,750` nonpositive price, `4,668` non-merchandise StockCodes, `33,664` exact dups, `11,304` aggregated lines) into `992,034` unique clean lines across `39,516` invoices & `4,723` SKUs (`GBP £`, `2,922` guest invoices kept out of RFM) with strict chronological split (`31,612` train / `7,904` held-out test, `0` overlap).
- Froze protocol (`5d7161c3aa3d0f62...`, `Profitability=UNAVAILABLE`, `Category=UNAVAILABLE`, UK `Europe/London` time), executed Phase 4 (`100%` FP-Growth/ECLAT parity at `0.02` & `0.015`, `7.7×` ECLAT speedup) + Phase 5 (`5,183` train RFM users, `K=3`, Silhouette `0.3336`), single-shot held-out evaluation (`7,366` contexts: Popularity `0.0228`, Traditional `0.0634`, Enhanced Balanced `0.0611`, `p=0.0410`), and unpooled Tri-Dataset Comparison (`A` vs `B` vs `C`).
- Integrated `uci_online_retail_ii` end-to-end across FastAPI, Spring Boot RBAC proxy, React dashboard + `PresentationModeModal` (Slides 3 & 15), verified with `88/88` Python tests, `61/61` Maven tests, Vite build (`0` leaked secrets), `8/8` live browser checks (`1366×768` & `1920×1080`, `docs/verification/phase9-external/`), and `15` Phase 9.1 docs. *(Phase 10 remains strictly untouched.)*

## Phase 10 — Final Engineering and Presentation Readiness
- Comprehensive end-to-end automated testing (`pytest`, JUnit/`MockMvc`, frontend checks), accessibility/responsiveness verification across 1366×768 and 1920×1080, final security audit, and academic compliance sign-off.

## Phase 9.2 — Photorealistic Product Imagery Checkpoint *(Partial — deferred)*
- Generated 11 of 180 photorealistic WebP packshots (BIQ-001, 004, 006, 010, 011, 013, 018, 051, 071, 126, 176) using image-generation capability; remaining 169 deferred due to quota exhaustion.
- Created resumable generation infrastructure: `scripts/resume_product_imagery.py`, `data/manifests/product_imagery_progress_manifest.json`, `data/manifests/product_asset_manifest.json`.
- Fixed `HomePage.jsx` to fetch pages 0+1 (all 180 SKUs), balanced 12-card grid, zero orphan rows, `#F7F6F1` studio backdrop.
- Added `frontend/src/utils/productImage.js` authoritative image resolver; fixed React `fetchPriority` DOM warning.
- Phase 9.2 NOT marked complete — resume with: `python scripts/resume_product_imagery.py`

## Phase 10 — Final Engineering and Presentation Readiness *(Completed)*
- Verified all 3 services healthy: FastAPI (8000), Spring Boot (8081, 180 SKUs seeded), Vite (5173).
- **149/149 automated tests passing**: 88 Python pytest + 61 Java JUnit, Vite build 1,604 modules — 0 errors.
- Scientific integrity: all 5 frozen research artifact SHA-256 hashes verified intact.
- Security audit: 0 credential leaks in dist, 0 CDN dependencies, 2 `.gitignore` gaps fixed.
- Created one-command startup/shutdown scripts (PowerShell + Bash): `scripts/start_basketiq_local.ps1`, `scripts/stop_basketiq_local.ps1`, `scripts/start_basketiq_local.sh`, `scripts/stop_basketiq_local.sh`.
- Implemented offline demo mode: `scripts/prepare_offline_demo.py` caches 13 API endpoints to `data/offline_demo/`; `docs/OFFLINE_DEMO_CHECKLIST.md` presenter guide.
- Phase 10 documentation: `PHASE_10_IMPLEMENTATION.md`, `PHASE_10_TEST_REPORT.md`, `PHASE_10_STARTUP_GUIDE.md`, `PHASE_10_SECURITY_AUDIT.md`, `FINAL_EXECUTION_REPORT.md`.
- Browser E2E verification (Journeys A–D, 4 viewports) pending quota reset — all prior phases verified in browser.
