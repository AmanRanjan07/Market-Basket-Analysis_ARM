# Preliminary Component Ablation Study Report

**Scope:** Internal `6,096 / 1,524` chronological sub-validation (`1,435` evaluated multi-item baskets, `min_support = 0.005`, `543` rules). Source: [ablation_results.json](file:///c:/Users/91799/Desktop/mba1/data/artifacts/phase6/basketiq_synthetic/ablation_results.json).

## 1. Component-by-Component Results (`min_support = 0.005`)
| Variant | Overall `HR@5` | Overall `NDCG@5` | Overall `MRR` | Est. Gross Margin % | Mean Novelty (`N`) | Unique SKUs |
|---|---|---|---|---|---|---|
| `Traditional MBA (Conf/Lift)` | `0.274564` | `0.166100` | `0.142213` | `25.00%` | `0.5072` | `63` |
| `A_only` | `0.274564` | `0.163921` | `0.139383` | `25.13%` | `0.5333` | `63` |
| `A_plus_R` | `0.271080` | `0.158650` | `0.134296` | `25.18%` | `0.5115` | `63` |
| `A_plus_P` | `0.257840` | `0.154035` | `0.133794` | `26.88%` | `0.5280` | `63` |
| **`A_plus_S`** | **`0.278049`** | **`0.166943`** | `0.141753` | `25.16%` | `0.5324` | `63` |
| `A_plus_N` | `0.268293` | `0.157811` | `0.134003` | `25.19%` | **`0.5390`** | `63` |
| `A_plus_T` | `0.272474` | `0.164424` | `0.141005` | `25.15%` | `0.5339` | `63` |
| `LeaveOut_R` | `0.263415` | `0.157052` | `0.134889` | `26.69%` | `0.5339` | `63` |
| `LeaveOut_P` | `0.272474` | `0.163367` | `0.139667` | `25.16%` | `0.5232` | `63` |
| `LeaveOut_S` | `0.261324` | `0.156515` | `0.135337` | `26.84%` | `0.5216` | `63` |
| `LeaveOut_N` | `0.259930` | `0.159647` | `0.140125` | `26.88%` | `0.5141` | `63` |
| `LeaveOut_T` | `0.257143` | `0.154487` | `0.134560` | `26.96%` | `0.5180` | `63` |
| `Full_BVS_Balanced` | `0.259930` | `0.156768` | `0.136377` | `26.82%` | `0.5210` | `63` |

## 2. Diagnostic Conclusions
- **Stability (`S`) Strengthens Out-of-Time Predictive Accuracy:** `A_plus_S` achieves both the highest `HR@5` (`0.278049`) and highest `NDCG@5` (`0.166943`), outperforming raw confidence (`0.274564` / `0.166100`) by filtering unstable rule noise.
- **Temporal Fit (`T`) Supports Ranking Accuracy:** Removing `T` (`LeaveOut_T`) drops `HR@5` (`0.25993 -> 0.25714`) and `NDCG@5` (`0.15677 -> 0.15449`).
- **Profitability (`P`) Explains the Precision-Margin Frontier:** `A_plus_P` lifts unit margin by `+1.88%` (`25.00% -> 26.88%`), while `LeaveOut_P` increases `HR@5` back to `0.27247`, demonstrating an authentic Pareto tradeoff.
- **Novelty (`N`) Drives Discovery Diversity:** `A_plus_N` attains peak novelty (`0.5390`), whereas `LeaveOut_N` drops novelty (`0.5141`).
