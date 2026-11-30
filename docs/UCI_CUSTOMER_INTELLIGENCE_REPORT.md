# UCI Online Retail II — Customer Intelligence, RFM & K-Means Clustering Report

## 1. Strict Customer Profiling Scope & Guest Invoice Isolation
Customer intelligence ran exclusively on identified customers inside the **`31,612` training invoices** (`5,183` distinct training customers; genuine `GBP` monetary totals). Clean invoices missing `Customer ID` (`2,922` overall across train+test) were strictly excluded from RFM & clustering so guest checkouts never pollute shopper identities.

## 2. Full RFM Feature Distributions (`5,183` Training Customers)
| Feature | Min | Q25 | Median | Mean | Q75 | Max |
|---|---:|---:|---:|---:|---:|---:|
| **Recency (days)** | `0.0` | `48.94` | `153.93` | `197.74` | `305.95` | `626.04` |
| **Frequency (orders)** | `1.0` | `1.0` | `3.0` | `5.61` | `6.0` | `274.0` |
| **Monetary (`GBP £`)** | `£1.55` | `£316.43` | `£775.00` | `£2,562.19` | `£2,021.39` | `£451,866.97` |

Extreme upper tail (`max = £451,866.97` and `max = 274` orders) reflects real UK B2B wholesale accounts coexisting alongside smaller individual gift buyers.

## 3. Seven Interpretable RFM Segments
| Segment | Customers | Share | Mean Recency (d) | Mean Freq | Mean Monetary (`£`) | Mean Basket Size |
|---|---:|---:|---:|---:|---:|---:|
| **Regular Shoppers** | `1,317` | `25.41%` | `222.23` | `1.67` | `£626.92` | `21.81` |
| **Champions** | `1,214` | `23.42%` | `36.16` | `14.66` | `£7,667.99` | `22.52` |
| **Hibernating Customers** | `860` | `16.59%` | `470.21` | `1.25` | `£390.17` | `18.58` |
| **Loyal Customers** | `582` | `11.23%` | `126.91` | `6.66` | `£2,258.78` | `19.76` |
| **At-Risk Customers** | `552` | `10.65%` | `325.53` | `5.10` | `£1,866.70` | `20.62` |
| **Potential Loyalists** | `443` | `8.55%` | `47.38` | `2.44` | `£901.47` | `20.51` |
| **New Customers** | `215` | `4.15%` | `43.78` | `1.00` | `£303.76` | `20.75` |

## 4. K-Means Unsupervised Clustering Diagnostics
Evaluated over `k ∈ [2, 8]` across standardized log-RFM behavioral features:
- **`K = 2`:** Silhouette `0.3778`, Davies-Bouldin `1.0918`, Seed ARI `1.0000`, sizes `{3311, 1872}`.
- **`K = 3` (Selected):** Silhouette **`0.333553`**, Davies-Bouldin **`1.158263`**, Calinski-Harabasz **`2461.2236`**, Seed Stability Mean ARI **`0.996313`**, sizes `{Cluster 0: 1,747 (mean £6,243.71, freq 12.42); Cluster 1: 640 (large-basket wholesale mean 53.61 items, AOV £632.09); Cluster 2: 2,796 (mean £503.56, freq 2.00)}`.
- **`K = 4..7`:** Silhouette drops to `0.2537–0.2939`.

**Honest Interpretation:** Moderate Silhouette (`< 0.40`) matches real retail customer behavior: spend and recency vary continuously rather than sitting in disconnected blobs. Category affinity (`category_slug = uncategorized`) is explicitly omitted because UCI lacks a native category column.
