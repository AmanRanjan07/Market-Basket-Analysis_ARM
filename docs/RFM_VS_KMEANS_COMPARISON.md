# BasketIQ — RFM Segments vs. K-Means Clusters Comparison (`rfm_segments.json`)

**Datasets:** `basketiq_synthetic` ($N = 954$ training customers), `legacy_instacart` ($N = 75$ training customers)  
**Comparison Metrics:** Adjusted Rand Index (`ARI = 0.213281`), Normalized Mutual Information (`NMI = 0.320380`) on `basketiq_synthetic`.  
*(Note: RFM quintile segments are deterministic rule-based groupings, NOT supervised ground truth; ARI/NMI measure structural correspondence only.)*

---

## 1. Cross-Tabulation (`basketiq_synthetic`, 7 RFM Segments × 2 K-Means Clusters)

| RFM Segment | Cluster 0: Frequent Active High-Spend | Cluster 1: Lower-Frequency Older-Recency | Segment Total |
| --- | ---: | ---: | ---: |
| **Champions** | `207` | `0` | `207` |
| **Loyal Customers** | `125` | `1` | `126` |
| **At-Risk Customers** | `80` | `44` | `124` |
| **Potential Loyalists** | `78` | `45` | `123` |
| **Regular Shoppers** | `36` | `152` | `188` |
| **Hibernating Customers** | `2` | `162` | `164` |
| **New Customers** | `0` | `22` | `22` |
| **Total** | **`528`** | **`426`** | **`954`** |

---

## 2. Methodological Comparison & Retaining Both

- **RFM Segmentation (`7` tiers):** Directly actionable and immediately interpretable by retail managers (`207/207` Champions align cleanly inside K-Means Cluster 0, and `162/164` Hibernating align inside Cluster 1), though splits on At-Risk & Potential Loyalists depend on continuous spend/recency trade-offs.
- **K-Means Clustering ($K = 2$):** Captures continuous multidimensional geometry (`log1p(R/F/M)`, basket size, repeat ratio, category entropy) cleanly without sharp quintile cliffs, while revealing continuous behavioural overlap (`Silhouette = 0.3235`).
- **Academic Rationale:** Retaining both allows Phase 6–9 research to leverage statistically grounded K-Means clusters alongside business-intuitive RFM lifecycle tiers.
