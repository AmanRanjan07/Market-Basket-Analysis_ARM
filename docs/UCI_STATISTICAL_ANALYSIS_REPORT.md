# UCI Online Retail II — Customer-Cluster Statistical Uncertainty Report

## 1. Inference Methodology
- **Resampling Method:** Customer-Cluster Paired Bootstrap preserving within-customer invoice correlation (guest invoices without `Customer ID` clustered at invoice granularity).
- **Clusters / Contexts:** **`3,317` independent clusters** covering **`7,366` held-out test baskets**.
- **Replicates / Seed:** `B = 2,000`, `seed = 20261126`.

## 2. 95% Customer-Cluster Bootstrap Confidence Intervals
| Variant | HR@5 Mean (95% CI) | NDCG@5 Mean (95% CI) | MRR Mean (95% CI) |
|---|---|---|---|
| `popularity_baseline` | `0.0228` `[0.0193, 0.0264]` | `0.0148` `[0.0125, 0.0173]` | `0.0137` `[0.0116, 0.0159]` |
| `traditional_0.02` | `0.0391` `[0.0342, 0.0443]` | `0.0309` `[0.0268, 0.0352]` | `0.0289` `[0.0251, 0.0331]` |
| `enhanced_balanced_0.02` | `0.0381` `[0.0332, 0.0433]` | `0.0294` `[0.0255, 0.0335]` | `0.0274` `[0.0237, 0.0313]` |
| `traditional_0.015` | **`0.0634` `[0.0573, 0.0697]`** | **`0.0507` `[0.0456, 0.0560]`** | **`0.0477` `[0.0426, 0.0529]`** |
| `enhanced_balanced_0.015` | `0.0611` `[0.0552, 0.0673]` | `0.0469` `[0.0420, 0.0522]` | `0.0436` `[0.0389, 0.0486]` |
| `enhanced_relevance_0.015` | `0.0608` `[0.0547, 0.0671]` | `0.0456` `[0.0410, 0.0508]` | `0.0422` `[0.0377, 0.0470]` |
| `enhanced_discovery_0.015` | `0.0607` `[0.0549, 0.0669]` | `0.0463` `[0.0414, 0.0515]` | `0.0429` `[0.0381, 0.0478]` |
| `association_plus_stability_0.015` | `0.0624` `[0.0564, 0.0687]` | `0.0491` `[0.0442, 0.0544]` | `0.0460` `[0.0412, 0.0509]` |

## 3. Paired Significance Tests (`B - A`, Two-Sided Cluster `p`)
| Comparison (`B` vs `A`) | Metric | Abs Diff | Rel % | 95% CI of Diff | `p`-Value | Stat. Sig. (`α=0.05`)? |
|---|---|---:|---:|---|---:|---|
| `traditional_0.015` vs `traditional_0.02` | `HR@5` | `+0.0243` | `+62.15%` | `[+0.0204, +0.0285]` | **`0.0005`** | **YES** (Threshold effect) |
| `enhanced_balanced_0.015` vs `traditional_0.015` | `HR@5` | `-0.0023` | `-3.64%` | `[-0.0045, -0.0003]` | **`0.0410`** | **YES** (Trad higher) |
| `enhanced_balanced_0.015` vs `traditional_0.015` | `NDCG@5` | `-0.0039` | `-7.62%` | `[-0.0056, -0.0022]` | **`0.0005`** | **YES** (Trad higher) |
| `enhanced_relevance_0.015` vs `traditional_0.015` | `HR@5` | `-0.0026` | `-4.07%` | `[-0.0050, -0.0003]` | **`0.0320`** | **YES** (Trad higher) |
| `association_plus_stability_0.015` vs `traditional_0.015` | `HR@5` | `-0.0010` | `-1.50%` | `[-0.0028, +0.0008]` | `0.3813` | **NO** (Indistinguishable) |
| `enhanced_balanced_0.015` vs `traditional_0.015` | `Novelty` (`n=4,970`) | `-0.0012` | `-0.33%` | `[-0.0018, -0.0006]` | **`0.0010`** | **YES** |
