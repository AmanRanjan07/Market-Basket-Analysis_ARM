# BasketIQ — Data Quality Report (Phase 3)

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**University / Dept / Batch:** KL University, CSE-1, Batch 95 (`DSCI-07`)  
**Pipeline Entrypoint:** `scripts/run_phase3_pipeline.py` (`ai-service/pipeline/preprocessing.py`)  

---

## 1. Purpose

This report documents the exact quantitative outputs, anomaly flags, missing-value counts, exclusion reconciliation, basket-size distributions, and leakage-free split metrics produced by running `scripts/run_phase3_pipeline.py` in Phase 3 across:

1. **Dataset A — Legacy Instacart-Format Benchmark** (`data/processed/legacy_instacart_clean/data_quality_report.json`)
2. **Dataset C — BasketIQ Synthetic Indian Supermarket Dataset** (`data/processed/basketiq_synthetic_clean/data_quality_report.json`)

> Live operational order counts from **Dataset D** (`live_app_orders`) are exported dynamically via `/api/internal/analytics/orders` and preprocessed through the same `preprocess_dataset(...)` function at runtime (`ai-service/pipeline/live_bridge.py`). Dataset B (optional large external benchmark) has documented loader support without requiring external upload or execution in CI.

---

## 2. Dataset A — Legacy Instacart-Format Clean Report

- **Source Directory:** `ai-service/dataset/` (unmodified)
- **Generated At (UTC):** `2026-11-25T15:37:05.523710+00:00`
- **Processing Duration:** `0.1463s`
- **Source File SHA-256 Hashes:**
  - `orders.csv`: `607fc18f318e2ac401a53c827ef4e4900ffd38c88e40d7bfe85217e0ed8b105b`
  - `order_products__prior.csv`: `88c919713bd5e24fe71d0b822dd770694e52aec1f34d6b150990fb1995043cdb`
  - `products.csv`: `c80811086ee7328777cacc92427c0a1c200631925ece3e0206690c966a9e0b8c`

### 2.1 Source & Reconciliation Counts

| Metric | Value | Notes |
| --- | ---: | --- |
| Source Orders | 300 | 75 customers × 4 orders |
| Source Customers | 75 | `instacart_user:<id>` |
| Source Products | 30 | Mapped to `LEG-001`..`LEG-030` |
| Source Order Items | 2,068 | Original line items |
| Exact Duplicate Orders Removed | 0 | No exact duplicates |
| Exact Duplicate Items Removed | 0 | No exact duplicates |
| Repeated `(order_id, product_id)` Aggregated | 0 | Unique within each order |
| Quarantined / Rejected Records | 0 | Schema valid |
| Unmatched Products | 0 | All 30 matched |
| Excluded Cancelled / Failed Items | 0 | Source lacks status column (`has_cancellation_status: false`) |
| **Clean Eligible Order Items** | **2,068** | Complete reconciliation |
| **Clean Eligible Transactions** | **300** | 100% preserved |

### 2.2 Missing Values Check

- **Orders CSV:** `0` missing values across `order_id`, `user_id`, `eval_set`, `order_number`, `order_dow`, `order_hour_of_day`, `days_since_prior_order`.
- **Order Items CSV:** `0` missing values across `order_id`, `product_id`, `add_to_cart_order`, `reordered`.

### 2.3 Legacy Anomalies Flagged (Preserved Without Silent Fabrication)

- `order_number_1_nonzero_days_since_prior`: **74**
- `users_starting_above_order_number_1`: **1**
- `order_number_1_reordered_items`: **253**

### 2.4 Basket Size, Frequency, Temporal Coverage & Split Summary

- **Basket Size Distribution (`300` baskets):** Single-item `0`, Multi-item `300`, Min `3`, Median `7.0`, Mean `6.8933`, Max `12`.
- **Product Frequency Distribution (`30` unique products):** Min orders `3`, Median orders `58.0`, Max orders `148`.
- **Customer Order Frequency (`75` unique customers):** Min `4`, Median `4.0`, Max `4`.
- **Temporal Coverage:** `has_calendar_dates: false`, `timezone: NOT_APPLICABLE_RELATIVE_ONLY`, `day_of_week_values: [0, 1, 2, 3, 4, 5, 6]`, `hour_of_day_range: [8, 20]`.
- **Train/Test Split (`PER_CUSTOMER_LATEST_ORDER_SEQUENCE`):** Train `225` transactions, Test `75` transactions, `leakage_verified: true`.

---

## 3. Dataset C — BasketIQ Synthetic Supermarket Clean Report

- **Source Directory:** `data/processed/basketiq_synthetic/` (seed `42`, `1,000` requested customers)
- **Generated At (UTC):** `2026-11-25T15:37:13.699498+00:00`
- **Processing Duration:** `0.5097s`
- **Source File SHA-256 Hashes:**
  - `orders.csv`: `ab67d3ff811fa29ff3fb1e2f4b67b2423d1329120dc82592ec03172edaafde0`
  - `order_items.csv`: `1bb22c5d1cf30080465d3926f0833449d2d568d6d80861daad693d206a541e78`
  - `products.csv`: `12bdbb117cfacabe0dca264ab68e879e5a7f61e02257a9c4254b0ce1964b6c36`

### 3.1 Source & Reconciliation Counts

| Metric | Value | Notes |
| --- | ---: | --- |
| Source Orders | 10,000 | Simulated over 12 months (`2025-11-05` to `2026-10-31`) |
| Source Active Customers | 976 | Out of 1,000 requested (`971` retained after excluding non-completed-only users) |
| Source Products in Catalogue | 180 | `BIQ-001`..`BIQ-180` across 10 categories |
| Source Order Items | 50,429 | Total generated item lines |
| Exact Duplicate Orders / Items Removed | 0 / 0 | Verified deduplicated |
| Repeated `(order_id, product_id)` Aggregated | 0 | Quantity summed cleanly when present |
| Quarantined / Rejected Records | 0 | Schema valid |
| Unmatched Products | 0 | 100% matched to catalogue SKUs |
| **Excluded Non-Completed Transactions** | **475** | `305` `CANCELLED` + `170` `PAYMENT_FAILED` |
| **Excluded Non-Completed Order Items** | **2,426** | Excluded from frequent itemset / basket corpus |
| **Clean Eligible Order Items** | **48,003** | `50,429 - 2,426 = 48,003` (exact reconciliation) |
| **Clean Eligible Transactions** | **9,525** | `10,000 - 475 = 9,525` |

### 3.2 Missing Values Check

- **Orders:** `0` missing values on `order_id`, `customer_id`, `order_sequence`, `transaction_timestamp`, `day_of_week`, `hour_of_day`, `transaction_status`, `shopping_context`, `is_synthetic`. Expected `976` `NULL` values for `days_since_prior_order` (one per customer's first order `order_sequence == 1`).
- **Order Items:** `0` missing values across all 8 columns (`order_id`, `product_id`, `sku`, `quantity`, `unit_price`, `cost_price`, `currency`, `add_to_cart_order`).

### 3.3 Basket Size, Frequency, Temporal Coverage & Split Summary

- **Basket Size Distribution (`9,525` clean baskets):**
  - Single-item baskets: `660` (retained in basket corpus; note single-item baskets contribute item support without creating 2-item pairs)
  - Multi-item baskets: `8,865`
  - Min: `1` | Median: `5.0` | Mean: `5.0397` | Max: `13`
- **Product Frequency Distribution (`180` unique products covered):** Min orders `14`, Median orders `233.5`, Max orders `1,414`.
- **Customer Order Frequency (`971` active clean customers):** Min orders `1`, Median orders `8.0`, Max orders `48`.
- **Temporal Coverage:** `has_calendar_dates: true`, `timezone: Asia/Kolkata`, Min timestamp `2025-11-05 07:57:37+05:30`, Max timestamp `2026-10-31 19:42:47+05:30`.
- **Train/Test Split (`CHRONOLOGICAL_TIMESTAMP_SPLIT`):** Train `7,620` transactions (80%), Test `1,905` transactions (20%), `leakage_verified: true`.

---

## 4. Verification Status

All counts above are verified directly from generated artifacts in `data/processed/legacy_instacart_clean/data_quality_report.json` and `data/processed/basketiq_synthetic_clean/data_quality_report.json`, and validated by `ai-service/tests/test_phase3_pipeline.py` (`21 passed` pytest suite).
