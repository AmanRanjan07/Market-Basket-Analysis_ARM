# BasketIQ — Final Acceptance Criteria (DSCI-07)

A genuine 100% academic & application completion sign-off requires **every** criterion below to be verified with concrete code, test, and runtime evidence:

| ID | Criterion | Verification Requirement | Current Status |
|---|---|---|---|
| **AC-01** | Data preprocessing & quality | Zero silent drops; missing/duplicate/cancelled/invalid handling verified | **PASS** (`test_phase3_pipeline.py`) |
| **AC-02** | Genuine FP-Growth & ECLAT | Exact support, confidence, lift & itemset parity on synthetic, legacy & UCI | **PASS** (`test_phase4_mining.py`) |
| **AC-03** | RFM, K-Means & Temporal Intel | 7-tier RFM, `K=2..8` clustering, `Asia/Kolkata` temporal contexts | **PASS** (`test_phase5_intelligence.py`) |
| **AC-04** | Composite BVS & Explanations | 6-component `(A, R, P, S, N, T)` scoring, weight profiles, `"Why this?"` | **PASS** (`test_phase6_enhanced_mba.py`) |
| **AC-05** | **Dynamic Live Customer Intelligence** | Two real `app_user:<id>` shoppers with different completed orders receive different personalized BVS rankings, `R`/`N` scores, and `LIMITED`/`ESTABLISHED_HISTORY` explanations | **PASS** (`test_phase12_dynamic_and_lifecycle.py`, `Phase12DynamicIntelligenceAndLifecycleTest.java`) |
| **AC-06** | **Operational Model Refresh** | Authorized admin triggers operational artifact refresh from live orders into `data/artifacts/operational/` without altering frozen research hashes | **PASS** (`OperationalModelManager`, `/api/admin/models/*`, `AdminDashboardPage.jsx`) |
| **AC-07** | **MySQL 8/9 Schema & Persistence** | `dev` profile boots cleanly with Flyway `V1`–`V4`; user, order, inventory & `storefront_visible` persist across backend restart | **BLOCKED — OWNER CREDS NEEDED (`GAP-3`)** |
| **AC-08** | Curated Storefront & Imagery | `80/80` storefront WebPs (`29` AI + `51` Blender 3D), `10/10` category WebPs, `180` research SKUs preserved | **PASS** (Browser + `pytest` + `mvn`) |
| **AC-09** | Security & Offline Projector Mode | JWT/role guards, cost redaction, `__BASKETIQ_OFFLINE_ADMIN__`, `28/28` snapshots | **PASS** (`test_phase10_readiness.py`) |
| **AC-10** | Full Regression & Production Build | All Python + Java tests passing, `vite build` clean, 0 frozen hash drift | **PASS** (`161/161` tests) |
