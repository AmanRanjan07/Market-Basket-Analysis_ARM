# BasketIQ — Final BVS Weight Sensitivity Analysis (Phase 9)

**Source Artifact:** [weight_sensitivity_results.json](../data/artifacts/phase9/weight_sensitivity_results.json)  
**Scope:** 4 canonical weight configurations across `min_support = 0.005` and `0.01` on held-out `basketiq_synthetic`.

## 1. Weight Configurations Normalized to Sum = 1.0

| Profile | $w_A$ | $w_R$ | $w_P$ | $w_S$ | $w_N$ | $w_T$ |
|---|---|---|---|---|---|---|
| `balanced` | 0.30 | 0.25 | 0.15 | 0.10 | 0.10 | 0.10 |
| `relevance_oriented` | 0.30 | 0.40 | 0.05 | 0.10 | 0.05 | 0.10 |
| `business_oriented` | 0.30 | 0.20 | 0.25 | 0.15 | 0.05 | 0.05 |
| `discovery_oriented` | 0.30 | 0.20 | 0.10 | 0.10 | 0.20 | 0.10 |

## 2. Sensitivity Metrics (`min_support = 0.005`, `1,761` contexts)

| Profile | HR@5 | NDCG@5 | Est. Margin % | Novelty | Top-5 Jaccard vs Balanced | Exact Order Agreement |
|---|---|---|---|---|---|---|
| `balanced` | 0.3027 | 0.1848 | 26.6702% | 0.544565 | 1.0000 | 1.0000 |
| `relevance_oriented` | **0.3089** | **0.1903** | 25.7644% | 0.547024 | 0.9032 | 0.4400 |
| `business_oriented` | 0.2942 | 0.1834 | **27.0926%** | 0.540091 | 0.9056 | 0.4350 |
| `discovery_oriented` | 0.3049 | 0.1869 | 26.2470% | **0.547962** | 0.9177 | 0.4800 |

## 3. Structural Findings
- **High Slate Stability, Meaningful Ordering Control:** Top-5 set overlap (`Jaccard`) remains high (`0.90–0.92`) across all 4 profiles because candidate eligibility is strictly governed by genuine FP-Growth rules, while exact ordering (`0.43–0.48`) responds predictably to weight steers.
- **No Knife-Edge Collapse:** None of the 4 profiles suffers catastrophic metric collapse across `min_support = 0.005` or `0.01`.
