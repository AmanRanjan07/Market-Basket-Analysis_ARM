# BasketIQ — Multi-Objective Pareto Trade-Off Report (Phase 9)

**Source Artifact:** [multi_objective_pareto.json](../data/artifacts/phase9/multi_objective_pareto.json)  
**Objectives Evaluated Jointly:** Predictive Accuracy (`HR@5`), Simulated Business Value (`Mean Est. Gross Margin %`), and Recommendation Diversity (`Mean Novelty Score`, `SKU Catalog Coverage`).

---

## Pareto Dominance Summary (`basketiq_synthetic` Held-Out Test)

| Model Variant | HR@5 | Est. Margin % | Novelty | Pareto Efficient? | Dominated By |
|---|---|---|---|---|---|
| `popularity_baseline` | 0.0897 | 25.2210% | — | No | `enhanced_*_0.005`, `enhanced_balanced_0.01` |
| `traditional_0.01` | 0.1539 | 24.2759% | 0.5025 | No | All `0.005` models & `enhanced_balanced_0.01` |
| `enhanced_balanced_0.01` | 0.1579 | 25.7192% | 0.5147 | No | All 4 `enhanced_*_0.005` variants |
| `traditional_0.005` | 0.2873 | 25.0642% | 0.5263 | No | Dominated on Margin/Novelty/Accuracy by `0.005` Enhanced variants |
| **`enhanced_balanced_0.005`** | **0.3027** | **26.6702%** | **0.5446** | **Yes** | Non-dominated |
| **`enhanced_relevance_0.005`** | **0.3089** | 25.7644% | 0.5470 | **Yes** | Non-dominated (max Relevance HR@5 & NDCG@5) |
| **`enhanced_business_0.005`** | 0.2942 | **27.0926%** | 0.5401 | **Yes** | Non-dominated (max Margin %) |
| **`enhanced_discovery_0.005`** | 0.3049 | 26.2470% | **0.5480** | **Yes** | Non-dominated (max Novelty) |

*Note:* `association_plus_stability_0.005` (`HR@5 = 0.3123`, `Margin = 24.99%`) is non-dominated when maximizing raw HitRate@5 without margin weight. Together, these configurations give category managers a transparent, tunable frontier across retail priorities.
