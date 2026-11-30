# BasketIQ — Customer Behavioural Profiling Report (`customer_profiles.py`)

**Module:** `ai-service/intelligence/customer_profiles.py` (`build_customer_profiles`)  
**Privacy Policy:** Pseudonymous `canonical_customer_id` namespaces (`basketiq_synthetic:*`, `instacart_legacy:*`, `app_user:*`); zero PII stored or exported.

---

## 1. Computed Training Population Statistics

| Dataset (`split=train`) | Training Customers | Training Orders | Mean Orders / Cust | Median Orders | Avg Basket Size | Avg Order Value (`INR`) | Repeat-Item Ratio | History Tiers (`EST / LIM / NO`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `basketiq_synthetic` (`FULL_RFM`) | **954** | `7,620` | `7.9874` | `6.0` | `5.0397` *(clean corpus)* | **₹698–₹756 tier (`avg: 699.x–715.x` per customer)** | Computed per customer | Established ($\ge 5$) & Limited (`1..4`) |
| `legacy_instacart` (`PARTIAL_RF`) | **75** | `225` | `3.0` | `3.0` | `6.8756` | `Unavailable` | `0.23–0.81` per cluster | All Limited (`3` train orders each) |

> **Critical Scope Verification:** While Dataset C contains `976` active customers across all `10,000` raw orders (`971` across all `9,525` clean orders), strictly **`954`** distinct customers have transactions prior to the chronological split cutoff (`2026-08-22T11:10:49+00:00`). The remaining `17` clean customers appeared exclusively in held-out test orders (`1,905`) and were excluded from Phase 5 training profiles.

---

## 2. Attribute Availability Matrix

| Feature Family | `basketiq_synthetic` (Dataset C) | `legacy_instacart` (Dataset A) | Live App (`Dataset D` via `/api/intelligence/me`) |
| --- | --- | --- | --- |
| Frequency, Units, Basket Size Stats | Available | Available | Available (`OrderRepository` completed orders) |
| Spend / Average Order Value (`INR`) | Available | **Unavailable (`null`)** | Available (`orders.total_amount`) |
| Calendar Recency / Consistency / Month | Available (`Asia/Kolkata`) | **Unavailable (`null`)** *(relative gaps only)* | Available (`orders.created_at`) |
| Product & Category Affinity / Diversity | Available (`10` aisles) | Available (`Legacy Dept 1..7`) | Planned Phase 7/live aggregation |
