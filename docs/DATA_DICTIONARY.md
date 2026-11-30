# Canonical Transaction Data Dictionary

**Policy:** Defined in [schemas.py](file:///c:/Users/91799/Desktop/mba1/ai-service/pipeline/schemas.py). Unavailable source attributes remain `null`/`NaN` and are never fabricated. Temporal presentation policy is `Asia/Kolkata`.

| Field | Type | Required | Nullable | Description & Rules |
|---|---|---|---|---|
| `source_dataset` | `string` | Yes | No | Provenance namespace (`instacart_legacy`, `instacart_research`, `basketiq_synthetic`, `basketiq_live_app`). |
| `source_transaction_id` | `string` | Yes | No | Native order identifier in source dataset. |
| `source_customer_id` | `string` | No | Yes | Native customer identifier (must not contain PII for live orders). |
| `source_product_id` | `string` | Yes | No | Native product ID or SKU in source dataset. |
| `canonical_transaction_id` | `string` | Yes | No | Globally collision-free `<source_dataset>:<source_transaction_id>`. |
| `canonical_customer_id` | `string` | Yes | No | Namespaced pseudonymous ID (`instacart_legacy:<id>`, `basketiq_synthetic:<id>`, `app_user:<id>`). |
| `canonical_product_id` | `string` | Yes | No | Namespaced product ID (`basketiq:BIQ-001`, `legacy_instacart:1`, `instacart_research:<id>`). |
| `quantity` | `number` | Yes | No | Positive integer/decimal quantity (> 0); repeated `(order_id, product_id)` lines are summed. |
| `unit_price` | `number` | No | Yes | Unit selling price (`>= 0`); `null` when absent in legacy/Instacart data. |
| `currency` | `string` | No | Yes | `INR`, `USD`, or `UNAVAILABLE`. |
| `cost_price` | `number` | No | Yes | Unit cost price (`>= 0`); `null` when unavailable (`LEGACY_SEED` / public research). |
| `transaction_timestamp` | `datetime` (ISO 8601) | No | Yes | Genuine/synthetic timestamp (`Asia/Kolkata` conversion); `null` if source lacks dates. |
| `order_sequence` | `integer` | No | Yes | Customer order sequence (`>= 1`). |
| `day_of_week` | `integer` | No | Yes | `0..6` (Python `day_of_week` Mon=0..Sun=6 for timestamped data; raw `order_dow` `0..6` for Instacart). |
| `hour_of_day` | `integer` | No | Yes | `0..23` local hour of transaction. |
| `days_since_prior_order` | `number` | No | Yes | Days since previous order (`>= 0`; `NaN` on customer's first order). |
| `transaction_status` | `enum` | Yes | No | `COMPLETED`, `CONFIRMED`, `PROCESSING`, `SHIPPED`, `DELIVERED`, `CANCELLED`, `PAYMENT_FAILED`, `PENDING_PAYMENT`, `RETURNED`, `REFUNDED`, or `UNKNOWN_UNAVAILABLE`. |
| `is_synthetic` | `boolean` | Yes | No | Explicit synthetic provenance flag (`true` for Datasets A & C). |
| `source_record_reference` | `string` | No | Yes | Traceability reference `<order_id>#<product_id>`. |
