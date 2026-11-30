# BasketIQ — Threshold Sensitivity Analysis Report (Training Data Only)

**Module:** `ai-service/mining/benchmark.py` (`run_threshold_sensitivity_analysis`)  
**Leakage Policy:** Executed strictly on training splits (`basketiq_synthetic`: $N = 7,620$; `legacy_instacart`: $N = 225$). Zero test orders accessed.

---

## 1. Observed Grid — `basketiq_synthetic` (`180` SKUs, `min_lift = 1.0`, `max_len = 3`)

| `min_support` | `min_conf` | Frequent Itemsets | Rules | Products in Rules (`/180`) | Product Cov | Tx Rule Cov | Mine Time (s) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `0.005` | `0.10` | `798` | `976` | `107` | `59.44%` | `99.54%` | `0.5039` |
| `0.005` | `0.20` | `798` | `526` | `105` | `58.33%` | `97.02%` | `0.5039` |
| `0.005` | `0.30` | `798` | `61` | `32` | `17.78%` | `39.44%` | `0.5039` |
| `0.005` | `0.50` | `798` | `0` | `0` | `0.00%` | `0.00%` | `0.5039` |
| **`0.010`** | **`0.20`** | **`272`** | **`164`** | **`37`** | **`20.56%`** | **`67.65%`** | **`0.1821`** |
| `0.010` | `0.10` | `272` | `248` | `38` | `21.11%` | `73.06%` | `0.1821` |
| `0.010` | `0.30` | `272` | `16` | `13` | `7.22%` | `29.71%` | `0.1821` |
| `0.010` | `0.50` | `272` | `0` | `0` | `0.00%` | `0.00%` | `0.1821` |
| `0.020` | `0.20` | `114` | `5` | `4` | `2.22%` | `22.47%` | `0.2477` |
| `0.030` | `0.10..0.50` | `65` | `0` | `0` | `0.00%` | `0.00%` | `0.0937` |
| `0.050` | `0.10..0.50` | `22` | `0` | `0` | `0.00%` | `0.00%` | `0.0509` |

---

## 2. Observed Grid — `legacy_instacart` (`30` Products, `N = 225`, Avg Len `6.88`)

| `min_support` | `min_conf` (`0.20` / `0.50`) | Frequent Itemsets | Rules (`0.20` / `0.50`) | Product Cov | Tx Rule Cov | Mine Time (s) |
| ---: | --- | ---: | --- | ---: | ---: | ---: |
| `0.005` | `0.20` / `0.50` | `1,066` | `1,904` / `1,585` | `96.67%` | `100.00%` | `0.1520` |
| `0.010` | `0.20` / `0.50` | `717` | `1,429` / `1,208` | `96.67%` | `100.00%` | `0.1463` |
| `0.020` | `0.20` / `0.50` | `526` | `1,258` / `1,042` | `86.67%` | `100.00%` | `0.0573` |
| `0.030` | `0.20` / `0.50` | `498` | `1,241` / `1,025` | `86.67%` | `100.00%` | `0.0436` |
| **`0.050`** | **`0.20`** / `0.50` | **`492`** | **`1,238`** / `1,022` | **`86.67%`** | **`100.00%`** | **`0.0350`** |

---

## 3. Trade-Off Analysis

- On the `180`-SKU store (`basketiq_synthetic`), pairwise co-occurrence density is spread across `10` aisles. Consequently, `min_support >= 0.03` finds zero 2-itemsets strong enough for `confidence >= 0.10`, whereas `min_support = 0.01, min_confidence = 0.20` captures `164` reliable rules backed by at least `77` orders (`mean confidence = 0.2550`, `mean lift = 3.8896`, `67.65%` basket coverage).
- Lowering `min_support` to `0.005` (`min_count = 39`) expands SKU coverage from `20.56%` to `58.33%` (`526` rules, `97.02%` transaction coverage) in `0.50s`, which can be evaluated explicitly in Phase 9 offline comparisons.
