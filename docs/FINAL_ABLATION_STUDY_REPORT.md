# BasketIQ — Final Component Ablation Study Report (Phase 9)

**Source Artifact:** [ablation_study_results.json](../data/artifacts/phase9/ablation_study_results.json)  
**Scope:** Frozen Held-Out Test (`basketiq_synthetic`, `1,761` eligible contexts, `min_support = 0.005`, `94.72%` availability).

| Ablation Variant | Active Signals | HR@5 | NDCG@5 | MRR | Est. Margin % | Novelty | Rerank Rate vs Trad |
|---|---|---|---|---|---|---|---|
| `traditional_0.005` | Baseline Confidence/Lift | 0.2873 | 0.1763 | 0.1557 | 25.0642% | 0.526309 | 0.0% |
| `A_plus_R` | Association + Customer Rel | 0.3106 | 0.1849 | 0.1556 | 24.9919% | 0.546547 | 90.59% |
| `A_plus_P` | Association + Profitability | 0.2987 | 0.1850 | 0.1612 | **26.9197%** | 0.541166 | 94.18% |
| `A_plus_S` | Association + Stability | **0.3123** | **0.1864** | 0.1568 | 24.9859% | 0.545999 | — |
| `A_plus_N` | Association + Novelty | 0.2998 | 0.1830 | 0.1556 | 25.1342% | **0.551594** | — |
| `A_plus_T` | Association + Context | 0.2953 | 0.1801 | 0.1561 | 25.0981% | 0.531840 | — |
| `full_minus_P` | A + R + S + N + T | **0.3112** | **0.1892** | 0.1617 | 25.0258% | 0.547910 | — |
| **`enhanced_balanced_0.005`** | **Full Balanced (A, R, P, S, N, T)** | 0.3027 | 0.1848 | 0.1593 | **26.6702%** | 0.544565 | 94.06% |

## Key Interpretations
1. **Why Each Signal Exists:** `S` (Temporal Stability) and `R` (Customer Relevance) provide the strongest predictive hit-rate boosts (`0.3123` and `0.3106` HR@5) by suppressing one-off associative flukes.
2. **Economic Trade-Off (`P`):** Adding simulated gross margin (`P`) trades roughly `-0.85 pp` of hit rate (`0.3112` in `full_minus_P` -> `0.3027` in `balanced`) in exchange for `+1.64 pp` higher recommended catalog margin (`25.03% -> 26.67%`).
3. **Novelty (`N`):** Prevents echo-chamber repetition of ubiquitous staples, increasing top-5 novelty from `0.5263` to `0.5516` (`A_plus_N`).
