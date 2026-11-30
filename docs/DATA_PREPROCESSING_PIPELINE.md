# BasketIQ — Transaction Data Preprocessing Pipeline (Phase 3)

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**Package:** `ai-service/pipeline/` (`schemas.py`, `provenance.py`, `identity_mapping.py`, `preprocessing.py`, `baskets.py`, `splits.py`, `live_bridge.py`)  
**CLI Runner:** `scripts/run_phase3_pipeline.py`  

---

## 1. Canonical Transaction Schema (`ai-service/pipeline/schemas.py`)

All supported datasets are transformed into a unified `CANONICAL_COLUMNS` schema validated against `CANONICAL_JSON_SCHEMA` (`2020-12`):

- **Identity & Provenance:** `source_dataset`, `source_transaction_id`, `source_customer_id`, `source_product_id`, `canonical_transaction_id`, `canonical_customer_id`, `canonical_product_id`, `is_synthetic`, `source_record_reference`
- **Quantities & Commercials:** `quantity` (`> 0`), `unit_price` (`>= 0` or `NULL`), `currency` (`INR`, `USD`, `UNAVAILABLE`), `cost_price` (`>= 0` or `NULL`)
- **Temporal & Sequence:** `transaction_timestamp`, `order_sequence` (`>= 1` or `NULL`), `day_of_week` (`0..6`), `hour_of_day` (`0..23`), `days_since_prior_order` (`>= 0` or `NULL`)
- **Lifecycle Status:** `transaction_status` (`ALLOWED_STATUSES`: `COMPLETED`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`, `PAYMENT_FAILED`, `PENDING_PAYMENT`, `RETURNED`, `REFUNDED`, `UNKNOWN_UNAVAILABLE`)

### Derived `Asia/Kolkata` Temporal Policy (`TIMEZONE_POLICY = "Asia/Kolkata"`)

- When calendar timestamps exist (`transaction_timestamp` non-null), timestamps are parsed as UTC and converted to `Asia/Kolkata` (`derived_date`, `derived_month`, `derived_quarter`, `is_weekend`, and `time_of_day_period`: `MORNING` [05–11], `AFTERNOON` [12–16], `EVENING` [17–20], `NIGHT` [21–04]).
- When source data contains only relative Instacart fields (`order_dow`, `order_hour_of_day`), calendar dates are explicitly left `NULL` rather than fabricated (`timezone: NOT_APPLICABLE_RELATIVE_ONLY`).

---

## 2. Deterministic Cleaning & Quarantine Stages

Both `preprocess_instacart_dataset(...)` and `preprocess_canonical_dataset(...)` execute:

1. **Schema & Source Hashing:** Verify required columns and compute SHA-256 checksums (`sha256_file`) of raw input CSVs before modification.
2. **Exact Duplicate Removal:** Remove exact duplicate order rows and exact duplicate item rows (`exact_order_dups`, `exact_item_dups`).
3. **Invalid Record Quarantine:** Vectorized checks isolate malformed records into `quarantined_records.csv` with explicit `reason_code` values rather than silently dropping rows:
   - Orders: `MISSING_ORDER_ID`, `CONFLICTING_DUPLICATE_ORDER_ID`, `UNSUPPORTED_STATUS`, `INVALID_ORDER_SEQUENCE`, `INVALID_TIMESTAMP`, or `INVALID_ORDER_FIELDS` (Instacart).
   - Items: missing `order_id`/`product_id`, orphan `order_id`, unknown `product_id`, non-positive `quantity`, negative `unit_price`, unsupported `currency`.
4. **Status Exclusion Separation:** Records with `EXCLUDED_STATUSES` (`CANCELLED`, `PAYMENT_FAILED`, `PENDING_PAYMENT`, `RETURNED`, `REFUNDED`) are retained in `excluded_transactions.csv` for audit reconciliation (`excluded_non_completed_transaction_count`) and removed from `clean_order_items.csv` / `eligible_baskets.json`.
5. **Within-Transaction Product Aggregation:** Multiple item lines for the same `(canonical_transaction_id, canonical_product_id)` are summed via `groupby(...).sum()` in `build_baskets(...)` so each basket holds unique items per transaction with cumulative quantity.
6. **Legacy Anomaly Auditing:** For Dataset A (`instacart_legacy`), preserves raw counts while flagging anomalies transparently in `data_quality_report.json` (`order_number_1_nonzero_days_since_prior`, `users_starting_above_order_number_1`, `order_number_1_reordered_items`).
7. **Atomic Output Artifacts:** Writes `clean_order_items.csv`, `eligible_baskets.json`, `excluded_transactions.csv`, `quarantined_records.csv`, `product_identity_mapping.csv`, `unmatched_products.csv`, `train_transactions.csv`, `test_transactions.csv`, `split_summary.json`, and `data_quality_report.json` atomically (`_atomic_write_text` / `_atomic_write_csv`).

---

## 3. Reconciliation Equation

Every run satisfies exact item-level reconciliation in `data_quality_report.json`:

$$\text{source\_order\_items} - \text{exact\_duplicate\_items\_removed} - \text{quarantined\_records} - \text{repeated\_items\_aggregated} - \text{excluded\_cancelled\_failed\_items} = \text{clean\_eligible\_order\_items}$$
