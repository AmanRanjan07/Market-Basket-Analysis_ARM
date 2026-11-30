# Dataset & Identity Mapping Audit (Phase 1)

**Audit Date:** 2026-11-25  
**Files Inspected:**
- `ai-service/dataset/{orders.csv, order_products__prior.csv, products.csv}`
- `data/raw/{orders.csv, order_products__prior.csv, products.csv}`
- `data/artifacts/{model_metadata.json, rules_v1.json}` (header/size only)
- `backend/src/main/resources/db/migration/{V1__init_schema.sql, V2__seed_initial_data.sql}`

---

## 1. Verified Dataset Inventory & Schema

Both `ai-service/dataset/` and `data/raw/` contain **byte-for-byte identical** CSV files (verified via SHA-256 checksums):

| File | Bytes | SHA-256 (prefix) | Rows | Columns | Nulls | Exact Row Duplicates |
|---|---:|---|---:|---|---:|---:|
| `orders.csv` | 6,896 | `607fc18f318e` | 300 | `order_id, user_id, eval_set, order_number, order_dow, order_hour_of_day, days_since_prior_order` | 0 | 0 |
| `order_products__prior.csv` | 23,541 | `88c919713bd5` | 2,068 | `order_id, product_id, add_to_cart_order, reordered` | 0 | 0 |
| `products.csv` | 1,028 | `c80811086ee7` | 30 | `product_id, product_name, aisle_id, department_id` | 0 | 0 |

*(Note: `order_products__train.csv`, `aisles.csv`, and `departments.csv` from the full Instacart Kaggle distribution are **not** present.)*

---

## 2. Quantitative Statistics & Data Quality Anomalies

### Orders (`orders.csv`)
- **Unique `order_id`:** 300 (1:1 with rows)
- **Unique `user_id`:** 75 (`1` through `75`), **exactly 4 orders per user** (`min=4, max=4, mean=4.0`)
- **`eval_set` values:** `{'prior': 300}` (no `'train'` or `'test'` split rows)
- **`order_number` distribution:** `{1: 74, 2: 75, 3: 75, 4: 75, 5: 1}` — **Anomaly:** one user's history starts at `order_number == 2` and ends at `5` instead of `1..4`.
- **`order_dow` values:** `[0..6]` — counts `{0: 47, 1: 39, 2: 48, 3: 42, 4: 39, 5: 39, 6: 46}`
- **`order_hour_of_day` range:** `8` to `20` (counts range from 18 to 30 per hour)
- **`days_since_prior_order` range:** `1` to `14` — **Anomaly:** All 74 rows with `order_number == 1` have non-zero `days_since_prior_order` (`min=1, max=14, mean=7.12`), whereas in genuine Instacart data a user's first order (`order_number == 1`) has `NaN`/missing `days_since_prior_order`.
- **Duplicate `(user_id, order_number)`:** 0

### Order Line Items (`order_products__prior.csv`)
- **Unique `order_id`:** 300 (0 orphan `order_id`s, 0 empty orders)
- **Unique `product_id`:** 30 (`1`..`30`, 0 orphan `product_id`s)
- **Duplicate `(order_id, product_id)`:** 0
- **`add_to_cart_order` range:** `1` to `12`
- **Basket size:** `min=3`, `max=12`, `mean=6.89` items/order
- **`reordered` values:** `{0: 1035, 1: 1033}` (~49.95%) — **Anomaly:** **253** line items belonging to `order_number == 1` are flagged `reordered == 1`, which is domain-invalid for a customer's first recorded order.

### Products (`products.csv`)
- **30 products** across `aisle_id` / `department_id` values `1..7` (note `aisle_id == department_id` for all 30 rows, and Category 8 `"Snacks & Beverages"` from `V2__seed_initial_data.sql` has 0 items in both CSV and DB seed).

---

## 3. Attribute Availability Assessment (Historical CSV vs. Live MySQL DB)

| Attribute Required by Capstone | Instacart CSVs | Live SmartGrocery MySQL DB (`V1__init_schema.sql`) | Resolution Strategy (No Fabrication) |
|---|---|---|---|
| Calendar timestamps / dates | **Absent** (only `order_dow`, `order_hour_of_day`, `order_number`, `days_since_prior_order`) | **Present** (`orders.created_at`, `updated_at`) | Use `order_dow`, `order_hour_of_day`, `order_number` sequence, and `days_since_prior_order` for Instacart; use `orders.created_at` for live store orders. **Never invent calendar dates.** |
| Cancelled / invalid orders | **Absent** (all 300 rows are `'prior'`) | **Present** (`orders.order_status`: `CANCELLED`, `PAYMENT_FAILED`, `PENDING_PAYMENT`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`) | Filter structural anomalies/duplicates/orphans in CSV preprocessing; exclude `CANCELLED` & `PAYMENT_FAILED` DB orders from positive basket mining while tracking cancellation stats separately. |
| Selling price | **Absent** | **Present** (`products.price`, `order_items.unit_price_snapshot`) | Join mapped `db_product_id` to live DB `products.price` (with explicit currency/unit metadata). |
| Product cost price & profit margin | **Absent** | **Absent** (no `cost_price` or `margin` column in `products`) | Add explicit `cost_price` (and optional `margin_pct` override) via Flyway `V3` migration + Admin UI editability. Clearly separate DB-backed cost prices from any documented synthetic sensitivity test assumptions. |
| Product active / stock status | **Absent** | **Present** (`products.active`, `products.stock_quantity`) | Filter recommendations against live DB `active = true` and `stock_quantity > 0`. |

---

## 4. Product & Customer Identity Mapping Audit (Issue D)

### Product Identity Mismatch
Comparing `ai-service/dataset/products.csv` (`product_id` 1..30) against `backend/src/main/resources/db/migration/V2__seed_initial_data.sql` (`products.id` 1..30):

- The 30 synthetic CSV products align 1-to-1 by ID (`1..30`) with the 30 seeded DB products **by culinary concept only** (e.g., CSV #1 `"Organic Roma Tomatoes"` vs. DB #1 `"Fresh Red Tomatoes (Tamatar)"`; CSV #9 `"Fresh Paneer Cottage Cheese"` vs. DB #9 `"Fresh Malai Paneer"`; CSV #25 `"Pure Clarified Desi Ghee Butter"` vs. DB #25 `"Pure Desi Cow Ghee"`).
- **Critical Failure Modes:**
  1. **No explicit mapping layer:** `recommend.py` emits raw CSV `product_id` and CSV `product_name`, while `RecommendationController.java:34` blindly calls `productService.getProductById(recProductId)`.
  2. **Catastrophic failure on real Kaggle Instacart data:** In the official Instacart dataset, `product_id=1` is `"Chocolate Sandwich Cookies"` and `product_id=24852` is `"Banana"`—arbitrary ID equality maps completely wrong products or throws `ResourceNotFoundException` (`productId > 30`).
  3. **Admin-created products (`id > 30`):** Completely unreachable by the model; deactivated/out-of-stock DB items are still recommended by `ai-service`.
  4. **Orphaned Artifact Contradiction:** `data/artifacts/rules_v1.json` actually stores DB product names (`"Fresh Red Tomatoes (Tamatar)"`, `"Garam Masala Powder"`) for IDs 1..30, whereas `products.csv` stores English/Instacart-style names (`"Organic Roma Tomatoes"`).

### Customer Identity Mismatch
- Instacart `orders.csv` contains anonymous shoppers `user_id` `1..75`.
- SmartGrocery `users` table (`V2__seed_initial_data.sql:4-6`) assigns `id = 1` to `'Admin User'` and `id = 2` to `'Rahul Sharma'`, with newly registered shoppers starting at `id = 3+`.
- `ai-service/main.py:82-97` (`GET /recommend/{user_id}`) passes `user_id` straight into `user_to_idx[user_id]`. Treating `users.id == instacart.user_id` is **scientifically invalid**: it assigns arbitrary synthetic shopper #1's history to the Admin account and shopper #2's history to Rahul Sharma.

### Proposed Identity-Mapping Strategy (Phase 3)
1. **Product Mapping (`product_external_mapping`):** Maintain an explicit mapping table/artifact `(source_system, external_product_id, external_product_name, db_product_id, match_method, confidence, verified)` with normalized-name + category matching, explicit `unmapped` tracking (never guessing on low-confidence matches), and live DB sync via `/api/internal/products`.
2. **Customer Identity Decoupling:** Keep `dataset_user_id` (`instacart:1..75`) strictly in the offline research/segmentation namespace (`source_user_key`). For live application users (`app_user:<id>`), derive preferences from their **actual MySQL `orders` / `order_items`**; when a live user has insufficient order history (cold-start), map them to global/segment/temporal rules rather than colliding with `instacart:user_id == app_user.id`.

---

## 5. Orphaned Artifacts Audit

- `data/artifacts/model_metadata.json` (`model_version: "fpgrowth_v1.0"`, `2026-10-29T15:26:13Z`): reports `train_transactions: 240`, `test_transactions: 60`, `frequent_itemsets_count: 6203`, `rules_generated: 299639`, `hit_rate@5: 0.8333`, `precision@5: 0.1667` (`min_support: 0.005`, `min_confidence: 0.1`, `min_lift: 1.05`).
- `data/artifacts/rules_v1.json`: **159 MB** JSON array of 299,639 rules (bloated due to `min_support = 0.005` on 240 transactions = minimum count 2, generating combinatorial rules up to 8+ items on a 30-item catalog).
- **Status:** Neither file is read by `ai-service/main.py` or `ai-service/recommend.py` (`ai-service` instead loads `ai-service/models/recommender.pkl`, which was **not** deserialized during this Phase 1 audit).

---

## 6. Phase 3 Data Engineering Resolution Summary

- **Dataset A (`legacy_instacart_clean`):** Preprocessed via `scripts/run_phase3_pipeline.py` with all 300 orders / 2,068 items reconciled cleanly (`0` dropped silently), legacy anomalies explicitly flagged (`74` `order_number_1_nonzero_days_since_prior`, `1` user starting above `order_number=1`, `253` `order_number_1_reordered_items`), strict `legacy_instacart:<id>` product isolation, and leakage-verified sequence split (`225` train / `75` test).
- **Dataset C (`basketiq_synthetic` -> `basketiq_synthetic_clean`):** Reproducible 12-month Indian supermarket dataset (`seed=42`, `1,000` requested / `976` active customers, `10,000` raw orders, `50,429` items across `180` SKUs) yielding `9,525` clean baskets (`48,003` clean items; `475` non-completed orders = `305` `CANCELLED` + `170` `PAYMENT_FAILED` excluded) and chronological split (`7,620` train / `1,905` test, `leakage_verified=true`). See [DATASET_PROVENANCE.md](./DATASET_PROVENANCE.md) and [DATA_QUALITY_REPORT.md](./DATA_QUALITY_REPORT.md).
