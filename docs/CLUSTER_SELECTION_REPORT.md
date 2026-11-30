# BasketIQ — Cluster Selection & Interpretation Report (`clustering_evaluation.json`)

**Scope:** Candidate `K = 2..8` evaluated with `random_state = 42`, `n_init = 20`, plus seed stability (`seeds 7, 99`).

---

## 1. Candidate Evaluation — `basketiq_synthetic` ($N = 954$ Training Customers)

| $K$ | Inertia | Silhouette | Davies-Bouldin | Calinski-Harabasz | Seed Stability (ARI) | Min Cluster Size | Meets Size Pref ($\ge 28$)? |
|---:|---:|---:|---:|---:|---:|---:|---|
| **`2`** *(Selected)* | **`3,811.39`** | **`0.3235`** | `1.2016` | `477.73` | **`1.0000`** | **`426`** (`528 / 426`) | **Yes** |
| `3` | `2,790.88` | `0.3356` | `0.9112` | `499.80` | `0.9856` | `16` | No |
| `4` | `2,216.85` | `0.2721` | `1.0565` | `500.98` | `1.0000` | `16` | No |
| `5` | `1,855.64` | `0.2729` | `1.0519` | `494.59` | `0.9863` | `16` | No |
| `6` | `1,645.96` | `0.2636` | `1.0956` | `469.75` | `1.0000` | `16` | No |
| `7` | `1,478.58` | `0.2439` | `1.0905` | `453.18` | `0.9833` | `16` | No |
| `8` | `1,368.26` | `0.2395` | `1.1016` | `430.22` | `0.9945` | `16` | No |

### Selected Cluster Profiles ($K = 2$) & Honest Limitations
- **Cluster 0 — `Frequent Active High-Spend Shoppers`:** `528` customers (`55.35%`), mean frequency `11.66` orders, mean spend `₹8,653.28`, mean recency `22.40` days, repeat ratio `0.2006`, top aisles: `Cooking Oils & Spices`, `Household Essentials`, `Dairy & Breakfast`.
- **Cluster 1 — `Lower-Frequency Older-Recency Shoppers`:** `426` customers (`44.65%`), mean frequency `3.43` orders, mean spend `₹2,106.32`, mean recency `85.66` days, repeat ratio `0.0380`.
- **Limitation Disclosed:** Silhouette `0.3235 < 0.40` indicates moderate continuous overlap rather than discrete cluster boundaries, and $K \ge 3$ isolates a 16-customer single-order outlier group. Therefore K-Means complements—rather than replaces—7-tier RFM segmentation.

---

## 2. Legacy Instacart Behavioural Clustering ($N = 75$)

- Selected **$K = 5$** (`silhouette = 0.2384`, `davies_bouldin = 1.2071`, `CH = 24.42`, stability `ARI = 0.9198`, min cluster size `9`: sizes `9, 9, 13, 23, 21`). Weak silhouette (`0.2384`) reflects equal `frequency = 3` across all 75 users and absence of monetary/calendar variance.
