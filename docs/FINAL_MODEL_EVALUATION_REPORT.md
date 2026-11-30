# BasketIQ — Final Held-Out Model Evaluation Report (Phase 9)

**Experiment ID:** `BASKETIQ-EXP-PHASE9-FINAL`  
**Frozen Configuration Hash:** `4e3fb4b24d4f5c10502df7fde3ea3311cc335e6bc8d260d4c81aee4df618574e`  
**Artifact Source:** [final_evaluation_results.json](../data/artifacts/phase9/final_evaluation_results.json)

---

## 1. Synthetic Benchmark (`basketiq_synthetic` — Dataset C)

- **Total Held-Out Test Orders:** `1,905` (`144` singleton baskets cleanly excluded from masked target completion).
- **Eligible Multi-Item Contexts:** `1,761` across `697` unique customers (`25` cold-start contexts, `1,736` repeat contexts).
- **Leave-One-Out Policy:** 1 cyclic masked target SKU per basket; identical rule candidate pool per `min_support` threshold.

| Variant | Avail | HR@3 | HR@5 | HR@10 | NDCG@5 | MRR | Est. Margin % | Novelty | SKU Cov |
|---|---|---|---|---|---|---|---|---|---|
| `popularity_baseline` | 100.0% | 0.0659 | 0.0897 | 0.1454 | 0.0585 | 0.0580 | 25.2210% | — | 6.67% |
| `traditional_0.01` | 63.88% | 0.1079 | 0.1539 | 0.1976 | 0.0984 | 0.0863 | 24.2759% | 0.502506 | 16.67% |
| `enhanced_balanced_0.01` | 63.88% | 0.1073 | 0.1579 | 0.1931 | 0.1003 | 0.0868 | 25.7192% | 0.514699 | 16.67% |
| `association_plus_stability_0.01` | 63.88% | 0.1130 | 0.1584 | 0.1959 | 0.1010 | 0.0875 | 23.7575% | 0.515944 | 16.67% |
| `traditional_0.005` | 94.72% | 0.1800 | 0.2873 | 0.3878 | 0.1763 | 0.1557 | 25.0642% | 0.526309 | 34.44% |
| **`enhanced_balanced_0.005`** | **94.72%** | **0.1931** | **0.3027** | **0.3827** | **0.1848** | **0.1593** | **26.6702%** | **0.544565** | **34.44%** |
| `enhanced_relevance_0.005` | 94.72% | 0.2016 | 0.3089 | 0.3844 | 0.1903 | 0.1639 | 25.7644% | 0.547024 | 34.44% |
| `enhanced_business_0.005` | 94.72% | 0.1925 | 0.2942 | 0.3776 | 0.1834 | 0.1611 | **27.0926%** | 0.540091 | 34.44% |
| `enhanced_discovery_0.005` | 94.72% | 0.1970 | 0.3049 | 0.3805 | 0.1869 | 0.1609 | 26.2470% | **0.547962** | 34.44% |
| `association_plus_stability_0.005` | 94.72% | 0.1970 | **0.3123** | 0.3833 | 0.1864 | 0.1568 | 24.9859% | 0.545999 | 34.44% |

---

## 2. Exploratory Legacy Cross-Check (`legacy_instacart` — Dataset A)
- **Sample:** `75` held-out orders across `30` dense SKUs (`0` singletons, `0` cold-start, no prices/timestamps).
- `popularity_baseline`: `HR@5 = 0.5333`, `NDCG@5 = 0.3413`, `MRR = 0.3052`, Coverage `40.00%`.
- `traditional_0.05`: `HR@5 = 0.9467`, `NDCG@5 = 0.7542`, `MRR = 0.6934`, `Novelty = 0.495790`, Coverage `86.67%`.
- `enhanced_balanced_0.05`: `HR@5 = 0.8267`, `NDCG@5 = 0.6549`, `MRR = 0.6176`, `Novelty = 0.549409`, Coverage `86.67%`.
- **Finding:** On a tiny `30`-SKU high-density staples dataset lacking prices and timestamps, purely rule-confidence staples (`traditional_0.05`) hit more held-out essentials, whereas novelty-aware Enhanced BVS trades staple repeat hits for exploratory discovery (`+10.8%` novelty lift).
