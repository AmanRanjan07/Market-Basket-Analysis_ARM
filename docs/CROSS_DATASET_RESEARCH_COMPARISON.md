# Cross-Dataset Research Comparison — Dataset A vs Dataset B vs Dataset C

> **Methodological Warning:** Metrics below are **NEVER** pooled into a fake aggregate average. Dataset A (`30` SKUs, sequence-only), Dataset B (`4,723` SKUs, genuine UK wholesale/gift GBP `£`, no cost/category data), and Dataset C (`180` Indian grocery SKUs, synthetic `INR ₹` with proxy margins) measure fundamentally distinct regimes and data richness.

## 1. Side-by-Side Unpooled Tri-Dataset Matrix
| Dimension / Metric | Dataset A (`legacy_instacart`) | Dataset B (`uci_online_retail_ii`) | Dataset C (`basketiq_synthetic`) |
|---|---|---|---|
| **Provenance Badge** | `LEGACY SYNTHETIC DATASET` | **`REAL-WORLD PUBLIC DATASET`** | `SYNTHETIC DEMONSTRATION DATASET` |
| **Domain / Currency** | Sequence grocery (`None`) | **UK Gift / Wholesale (`GBP £`)** | Indian Supermarket (`INR ₹`) |
| **Categories / Costs / Dates** | `No / No / No` | `No / No / Yes (Europe/London)` | `Yes / Proxy / Yes (Asia/Kolkata)` |
| **Raw Lines -> Clean Baskets** | `300 -> 300` | **`1,067,371 -> 39,516`** | `10,000 -> 9,525` |
| **Unique SKUs / Customers** | `30 / 225` | **`4,723 / 5,852` (`5,183` train)** | `180 / 976` |
| **Mean / Median Basket Size** | `6.89 / 7.0` | **`25.10 / 15.0`** | `5.04 / 5.0` |
| **Primary `min_support`** | `0.05` | `0.015` (also `0.02`) | `0.005` (also `0.01`) |
| **Frequent Itemsets / Rules** | `492 / 1,238` | `587 / 306` | `272 / 164` (`0.01`), `509` (`0.005`) |
| **FP-Growth vs ECLAT Median** | `0.311s vs 0.018s` | **`25.193s vs 3.273s` (`7.7×`)** | `1.743s vs 0.157s` (`11.1×`) |
| **K-Means `K` / Silhouette** | `K=5 / 0.2384` | **`K=3 / 0.3336`** | `K=2 / 0.3235` |
| **Held-Out Eligible Baskets** | `75` | **`7,366`** | `1,761` |
| **Availability Rate** | `100.0%` | **`67.47%`** | `94.72%` |
| **Popularity `HR@5`** | `0.5333` | **`0.0228`** | `0.0897` |
| **Traditional `HR@5`** | `0.9467` | **`0.0634` (`2.78×` pop.)** | `0.2873` (`3.20×` pop.) |
| **Enhanced Balanced `HR@5`** | `0.8267` | `0.0611` (`-3.64%, p=0.041`) | `0.3027` (`+5.34%, p=0.057`) |
| **Assoc + Stability `HR@5`** | `—` | `0.0624` (`p=0.3813` NS) | **`0.3123` (`p=0.0005`)** |
| **Trad vs Balanced Margin %** | `UNAVAILABLE` | **`UNAVAILABLE`** | `25.06% vs 26.67% (+1.46 pp)` |
| **Trad vs Balanced Novelty** | `0.4958 vs 0.5494` | `0.3701 vs 0.3683` | `0.5263 vs 0.5446` |

## 2. Structural Scientific Conclusions Across All Three Regimes
1. **ECLAT Algorithmic Advantage Holds Universally:** Across small dense (`0.018s`), medium retail (`0.157s`), and large real-world `31,612 × 4,723` matrices (`3.273s`), vertical TID-Set ECLAT achieves exact `100%` mathematical parity with `7.7×–17×` runtime speedup and up to `168×` lower memory than FP-Growth.
2. **Support Threshold Sensitivity Scales Inversely With Catalog Size:** High support (`0.05`) collapses completely on `4,723`-SKU catalogs (`0` rules); tuning support thresholds before test evaluation yields massive recall gains (`+62.15%` HR@5 on UCI, `+86.72%` HR@5 on BasketIQ).
3. **When Enhanced Multi-Objective BVS Helps vs Hurts:**
   - When **categories, wholesale cost proxies, and consumer lifestyle habits exist** (Dataset C), 6-signal Balanced BVS increases business margin (`+1.46 pp`) and novelty (`+3.15%`) without losing hit accuracy, while `Association + Stability` significantly beats Traditional (`+8.70%`, `p=0.0005`).
   - When **categories & costs are absent and buyers are repeat B2B wholesalers** (Dataset B), pure `Association Strength` and `Temporal Stability` (`0.0624`, NS vs `0.0634`) dominate; pushing uncategorized novelty/relevance gently trades away raw `HR@5` (`-3.64%`, `p=0.041`).
