# BasketIQ — Statistical Uncertainty & Hypothesis Testing Report (Phase 9)

**Source Artifact:** [statistical_uncertainty_results.json](../data/artifacts/phase9/statistical_uncertainty_results.json)  
**Methodology:** Customer-Cluster Paired Bootstrap (`B = 2,000` replicates, `seed = 20261126`) clustered by `canonical_customer_id` (`697` unique customers across `1,761` evaluation contexts, or `678` customers / `1,668` covered contexts for margin/novelty comparisons) so repeated orders from the same shopper are never treated as independent observations.

---

## 1. 95% Confidence Intervals (`HR@5`, Held-Out Dataset C)

| Variant | Mean HR@5 | 95% Bootstrap CI |
|---|---|---|
| `popularity_baseline` | 0.089722 | `[0.077350, 0.104464]` |
| `traditional_0.01` | 0.153890 | `[0.137484, 0.170039]` |
| `enhanced_balanced_0.01` | 0.157865 | `[0.141285, 0.174670]` |
| `traditional_0.005` | 0.287337 | `[0.267079, 0.307891]` |
| `enhanced_balanced_0.005` | 0.302669 | `[0.280479, 0.323915]` |
| `association_plus_stability_0.005` | 0.312323 | `[0.290322, 0.333818]` |

---

## 2. Paired Two-Sided Sign-Flip Bootstrap Comparisons ($\alpha = 0.05$)

| Metric | Reference (A) | Challenger (B) | Δ (B − A) | Rel Δ | 95% Paired CI | Two-Sided p-value | Verdict |
|---|---|---|---|---|---|---|---|
| HitRate@5 (0.005) | `traditional_0.005` | `enhanced_balanced_0.005` | +0.015332 | +5.34% | `[0.000000, 0.030321]` | **0.0570** | Not Significant (α=0.05) |
| NDCG@5 (0.005) | `traditional_0.005` | `enhanced_balanced_0.005` | +0.008462 | +4.80% | `[-0.003516, 0.019886]` | **0.1464** | Not Significant (α=0.05) |
| HitRate@5 (0.005) | `traditional_0.005` | `association_plus_stability_0.005` | +0.024986 | +8.70% | `[0.012520, 0.036602]` | **0.0005** | **Significant** |
| HitRate@5 (0.01) | `traditional_0.01` | `enhanced_balanced_0.01` | +0.003975 | +2.58% | `[-0.006050, 0.014270]` | **0.5157** | Not Significant (α=0.05) |
| Support 0.005 vs 0.01 | `traditional_0.01` | `traditional_0.005` | +0.133447 | +86.72% | `[0.116636, 0.150686]` | **0.0005** | **Significant** |
| Top-5 Est. Margin % | `traditional_0.005` | `enhanced_balanced_0.005` | +1.462185 pp | +5.77% | `[1.359626, 1.566042]` | **0.0005** | **Significant** |
| Top-5 Mean Novelty | `traditional_0.005` | `enhanced_balanced_0.005` | +0.016621 | +3.15% | `[0.015448, 0.017781]` | **0.0005** | **Significant** |
