# BasketIQ — Final Integration Verification (Phase 14)

**Capstone Title:** Market-Basket Analysis and Association-Rule Mining (KL University — CSE-1, Batch 95, Use Case DSCI-07)  
**Guide:** Dr. Burra Lakshmi Ramani  
**Date:** 2026-11-27

---

## 1. Operational Model Activation & Rollback Integration

- **Implementation:** `EnhancedMBAService` (`ai-service/enhanced_mba/service.py`) now checks `OperationalModelManager.get_status()["activeVersion"]` on `basketiq_synthetic` queries, loads `data/artifacts/operational/versions/<activeVersion>/fp_growth_rules.json` with automatic cache invalidation on version change, falls back cleanly to frozen research rules when no operational version is active or when operational rules yield 0 candidates, and exposes `operationalModelVersion`, `operationalSourceProvenance`, and `operationalFallbackUsed`.
- **Verification (`test_recommendation_engine_consumes_active_operational_model_and_rollback`):**
  1. Baseline (no active operational version): uses frozen research baseline (`operationalModelVersion: None`).
  2. Activated `v1` (`BIQ-001 -> BIQ-176`): recommendations immediately returned `BIQ-176` with `operationalSourceProvenance = "LIVE_APPLICATION_ORDERS"`.
  3. Activated `v2` (`BIQ-001 -> BIQ-166`): cache invalidated automatically and recommendations returned `BIQ-166`.
  4. Insufficient volume refresh (`1` order): preserved `v2` without fabricating rules (`INSUFFICIENT_VOLUME`).
  5. Rollback to `v1`: recommendations immediately reverted to `BIQ-176`.

---

## 2. Real MySQL Configuration & Exact Blocker

- **Local MySQL Detection:**
  - **Port `3306` Owner:** **MySQL 9.4 (`MYSQL94`)** (`C:\ProgramData\MySQL\MySQL Server 9.4\my.ini` -> `port=3306`), client executable: `C:\Program Files\MySQL\MySQL Server 9.4\bin\mysql.exe`. (`MySQL80` is configured on port `3307`.)
  - `scripts/start_basketiq_local.ps1` now respects `$env:SPRING_PROFILES_ACTIVE` (defaulting to `test` when unset, supporting `dev` when configured).
  - Flyway migrations `V1`–`V4` exist under `backend/src/main/resources/db/migration/` and pass schema validation in test runs.
- **Operational Model Component Compatibility:**
  - When an operational version is active (`data/artifacts/operational/registry.json`), `EnhancedMBAService` consumes its `fp_growth_rules.json` for `A` (association strength) and pairs it with canonical `basketiq:<sku>`-keyed `P` (catalogue profitability), `S` (rule stability, `None`/renormalized for brand-new live rules not yet in 4-window history), `N` (global novelty + live personal unfamiliarity), `T` (`Asia/Kolkata` temporal context), and `R` (live `app_user:<id>` order history)—never mixing incompatible dataset namespaces.
- **Exact Blocker:** `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME`, and `SPRING_DATASOURCE_PASSWORD` are `UNSET` in the environment. Live MySQL `dev` boot and cross-restart persistence are **BLOCKED** pending owner MySQL credentials (H2 test runs are explicitly **not** reported as MySQL verification).

### Step-by-Step Owner Instructions for MySQL `dev` Verification

1. Create an isolated schema and restricted account in local MySQL (without using `root` for the app):
   ```sql
   CREATE DATABASE IF NOT EXISTS basketiq_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER IF NOT EXISTS 'basketiq_app'@'localhost' IDENTIFIED BY '<choose-strong-local-password>';
   GRANT ALL PRIVILEGES ON basketiq_dev.* TO 'basketiq_app'@'localhost';
   FLUSH PRIVILEGES;
   ```
2. Set local environment variables (in PowerShell, never committed):
   ```powershell
   $env:SPRING_PROFILES_ACTIVE = "dev"
   $env:SPRING_DATASOURCE_URL = "jdbc:mysql://localhost:3306/basketiq_dev?useUnicode=true&characterEncoding=UTF-8&serverTimezone=UTC&allowPublicKeyRetrieval=true&useSSL=false"
   $env:SPRING_DATASOURCE_USERNAME = "basketiq_app"
   $env:SPRING_DATASOURCE_PASSWORD = "<your-local-password>"
   ```
3. Start the stack (`.\scripts\start_basketiq_local.ps1`), verify Flyway `V1`–`V4` + 180/80 seeding, register a customer, complete a simulated order, restart via `stop_basketiq_local.ps1` -> `start_basketiq_local.ps1`, and confirm customer, order, and inventory persistence.

---

## 3. Gemini & Razorpay Readiness (Mock / Simulation Verified)

- **Gemini Assistant:** `GEMINI_API_KEY` is `UNSET`; `ai-service` runs in deterministic `mock` mode. Product search, comparison, Meal-to-Cart, budget optimization (`₹40` delivery `< ₹500`), unit math, stock validation, explicit cart confirmation, and offline fallback are verified (`test_phase8_assistant.py` + live browser `"dal tadka"`). Live Gemini verification requires separate owner authorization and `GEMINI_API_KEY`.
- **Razorpay:** `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` are `UNSET`; explicit simulation mode is active. Server-side order creation, amount calculation, HMAC payment signature validation, webhook signature verification, payment-to-order binding, duplicate webhook idempotency, and failed-payment stock restoration are verified (`RazorpayServiceTest` + `SecurityIntegrationTest`).
