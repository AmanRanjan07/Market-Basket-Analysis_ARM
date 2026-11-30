# BasketIQ — Leakage-Free Train/Test Split Strategy (Phase 3)

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**Implementation:** `ai-service/pipeline/splits.py` (`build_train_test_splits`)  

---

## 1. Anti-Leakage Objective

Random transaction shuffling leaks future purchase patterns into training itemsets and misrepresents temporal generalization. Phase 3 replaces arbitrary random splitting with deterministic, leakage-verified partitioning tailored to each dataset's temporal richness.

---

## 2. Two-Tier Splitting Hierarchy (`build_train_test_splits`)

### Tier 1: `CHRONOLOGICAL_TIMESTAMP_SPLIT` (Datasets C & D)

Used whenever all clean baskets carry valid `transaction_timestamp` values:
1. Convert timestamps to UTC and sort deterministically by `[_ts, canonical_transaction_id]`.
2. Target `train_ratio = 0.80` (`split_idx = int(len(df) * 0.8)`).
3. Enforce a **strict timestamp boundary**: train satisfies `_ts <= cutoff_ts` and test satisfies `_ts > cutoff_ts`.
4. **Assertion Verified (`leakage_verified`):** Programmatically confirms `train_df["_ts"].max() < test_df["_ts"].min()`.

- **Dataset C (`basketiq_synthetic_clean`) Result:**
  - `strategy`: `CHRONOLOGICAL_TIMESTAMP_SPLIT`
  - `train_transactions`: **7,620**
  - `test_transactions`: **1,905**
  - `leakage_verified`: **`true`**

### Tier 2: `PER_CUSTOMER_LATEST_ORDER_SEQUENCE` (Dataset A)

Used when calendar timestamps are unavailable (`has_calendar_dates: false`) but `order_sequence` exists:
1. For each multi-order customer (`max_seq > 1`), hold out their latest order (`order_sequence == max_seq`) as test and retain earlier orders as train.
2. **Assertion Verified (`leakage_verified`):** Programmatically confirms for every common customer that `max(train.order_sequence) < min(test.order_sequence)`.

- **Dataset A (`legacy_instacart_clean`) Result:**
  - `strategy`: `PER_CUSTOMER_LATEST_ORDER_SEQUENCE`
  - `train_transactions`: **225**
  - `test_transactions`: **75**
  - `leakage_verified`: **`true`**

---

## 3. Outputs Emitted Per Dataset

Each cleaned dataset directory writes:
- `train_transactions.csv`
- `test_transactions.csv`
- `split_summary.json` (plus summary metadata mirrored in `data_quality_report.json`)

Both `CHRONOLOGICAL_TIMESTAMP_SPLIT` and `PER_CUSTOMER_LATEST_ORDER_SEQUENCE` temporal ordering invariants are unit-tested in `ai-service/tests/test_phase3_pipeline.py`.
