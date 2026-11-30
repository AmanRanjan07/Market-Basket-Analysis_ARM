# Phase 9.1 Verification & Test Report — UCI External Validation

## 1. Automated Unit & Integration Test Results
- **Python Test Suite (`pytest ai-service/tests -v`):** **`88 / 88 PASSED`** (`20.00 s`)
  - Includes `81` preserved prior phase tests (Phases 3, 4, 5, 6, 8, 9, security) + `7` new Phase 9.1 tests in `ai-service/tests/test_phase9_external_uci.py`:
    1. `test_excel_serial_date_and_sheet_inspector`
    2. `test_uci_preprocessing_cleaning_reconciliation_and_guest_isolation`
    3. `test_real_uci_leakage_audit_and_frozen_protocol_integrity`
    4. `test_namespace_disjointness_across_three_datasets`
    5. `test_missing_profitability_weight_renormalization`
    6. `test_uci_artifacts_parity_and_customer_rfm_honesty`
    7. `test_fastapi_uci_endpoints_and_security`
- **Java Spring Boot Suite (`mvn -f backend/pom.xml test`):** **`61 / 61 PASSED`** (`0` failures, `0` errors, `0` skipped)
  - Includes `59` preserved tests + `2` new tests in `Phase9AnalyticsIntegrationTest.java`:
    1. `adminCanAccessExternalUciDatasetAndCrossDatasetCsvExport`
    2. `customerRejectedFromUciDatasetAndInvalidDatasetNormalizedSafely`

## 2. Frontend Build & Static Secret Scan
- **Vite Production Build (`npm --prefix frontend run build`):** `1603 modules transformed`, clean bundle in `12.22 s`.
- **Bundle Secret Scan (`frontend/dist/`):** `0` real secrets leaked (`Select-String` found only the intentional UI guard literal `rzp_test_placeholder` in `CheckoutPage.jsx`).

## 3. Live Isolated Authenticated Browser Verification (`1366×768` & `1920×1080`)
- **Stack:** FastAPI `:8000` (`ASSISTANT_PROVIDER_MODE=mock`) + Spring Boot H2 `@Profile("test")` `:8081` + Vite `:5173`.
- **Checks Executed (`8 / 8 PASS`, `0` uncaught JS errors, `0` HTTP 5xx errors):**
  1. Unauthenticated `/admin` redirected cleanly to `/login`; storefront `/` rendered cleanly in `INR ₹` (`180` SKUs, zero UCI leakage).
  2. Authenticated `ROLE_ADMIN` sign-in (`admin.test@basketiq.local`) -> `/admin` default Dataset C verified.
  3. Global Dataset Selector switch -> Dataset B (`uci_online_retail_ii`, `39,516` · `GBP £`, `REAL-WORLD PUBLIC DATASET` badge, `Profitability UNAVAILABLE`).
  4. `Data & Split Pipeline` (`1,067,371` -> `39,516`, `2,922` guest invoices, UK `36,184`, `0` train/test overlap) & `Association Mining Lab` (uncategorized guard, `100%` FP-Growth/ECLAT parity at `0.02` & `0.015`).
  5. `Customer Intelligence` (`5,183` users, `GBP £` axis, `K=3`, Silhouette `0.3336`) & `Temporal Analytics` (`Europe/London`, `60.7%` afternoon, `87.69%` weekday, `7x24` grid).
  6. `BVS Simulator Lab` (`22697, 22699` simulated live, `Est. Margin P` omitted / `0.00` effective weight).
  7. `Research Evaluation` (`1920×1080` viewport): Dataset B held-out table (`7,366` contexts) + `Cross-Dataset Comparison` (`A` vs `B` vs `C` side-by-side without pooling).
  8. `Presentation Mode` Slide 3 & Slide 15 verified + Dataset A (`legacy_instacart`) switch cleanly rendered (`0` horizontal overflow).
- **Archived Screenshots:** `docs/verification/phase9-external/` (`step_12_shot_1_01_storefront_inr_1366.png` through `step_45_shot_1_10_dataset_a_legacy_1920.png` + `final_step_45_host_verified.png`).
