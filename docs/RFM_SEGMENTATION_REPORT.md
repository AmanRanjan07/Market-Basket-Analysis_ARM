# BasketIQ — RFM Segmentation Results Report (`rfm_segments.json`)

**Dataset:** `basketiq_synthetic` (`FULL_RFM`, `954` eligible training customers up to `2026-08-22T11:10:49+00:00`; `1,905` held-out test orders excluded)  

---

## 1. Population R / F / M Distributions

| Dimension | Count | Min | Q25 | Median | Mean | Q75 | Max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Recency (days)** | `954` | `0.00` | `11.06` | `30.04` | `50.65` | `68.94` | `281.10` |
| **Frequency (orders)** | `954` | `1` | `3` | `6` | `7.99` | `11` | `39` |
| **Monetary (`INR`)** | `954` | `₹15.00` | `₹2,146.75` | `₹4,483.50` | `₹5,729.80` | `₹7,897.75` | `₹29,668.00` |

---

## 2. Segment Population Summary (Non-Overlapping Deterministic Rules)

| Segment | Classification Rule | Customers | Share | Mean Recency (d) | Mean Freq | Mean Monetary (`INR`) | Mean Basket Size |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Champions** | `r >= 4 and f >= 4 and m >= 4` | `207` | `21.70%` | `9.03` | `15.52` | `₹11,577.15` | `5.22` |
| **Regular Shoppers** | Remaining full-RFM customers | `188` | `19.71%` | `46.17` | `4.06` | `₹2,719.46` | `4.79` |
| **Hibernating Customers** | `r == 1 and f <= 2` | `164` | `17.19%` | `149.70` | `2.38` | `₹1,684.80` | `4.86` |
| **Loyal Customers** | `r >= 3 and f >= 4 and (f+m)/2 >= 3.5` | `126` | `13.21%` | `25.88` | `12.05` | `₹8,583.06` | `5.00` |
| **At-Risk Customers** | `r <= 2 and f >= 3` | `124` | `13.00%` | `68.39` | `8.45` | `₹5,832.61` | `4.94` |
| **Potential Loyalists** | `r >= 4 and 2 <= f <= 3` | `123` | `12.89%` | `9.79` | `5.28` | `₹3,658.84` | `5.01` |
| **New Customers** | `r >= 4 and f == 1 and m <= 3` *(percentile boundary rank)* | `22` | `2.31%` | `12.54` | `1.73` | `₹1,247.50` | `5.34` |
| **Total** | — | **`954`** | **`100.00%`** | — | — | — | — |

- **`legacy_instacart` (`PARTIAL_RF_BEHAVIOURAL`):** All `75` training customers have `total_orders = 3` (sequence holdout leaving 3 orders each) and absent monetary/calendar attributes -> `Behavioural Low-History (Partial RF)` (`75`, `100.0%`).
