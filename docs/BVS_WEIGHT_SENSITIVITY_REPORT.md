# BVS Weight Sensitivity Report (Internal Sub-Validation)

Measured strictly on identical candidate pools across `1,435` chronological multi-item validation orders in `sub_val` (`min_support = 0.005` and `0.01`, trained exclusively on `6,096` `sub_train` orders). Source: [weight_sensitivity_results.json](file:///c:/Users/91799/Desktop/mba1/data/artifacts/phase6/basketiq_synthetic/weight_sensitivity_results.json).

## 1. Sensitivity Comparison at `min_support = 0.005` (`543` sub-train rules, `93.45%` availability)
| Weight Profile | Overall `HR@5` | Overall `NDCG@5` | Mean Est. Gross Margin % | Mean Novelty (`N`) | Unique Top-5 SKUs | Top-5 Jaccard vs `balanced` |
|---|---|---|---|---|---|---|
| `balanced` | `0.259930` | `0.156768` | `26.82%` | `0.520977` | `63` | `1.0000` |
| `relevance_oriented` (`wR=0.40`) | `0.266899` | `0.158798` | `25.87%` | `0.510536` | `63` | `0.7953` |
| `business_oriented` (`wP=0.25`) | `0.261324` | `0.157824` | **`27.20%`** | `0.517518` | `63` | `0.8980` |
| `discovery_oriented` (`wN=0.20`) | `0.259930` | `0.154718` | `26.40%` | **`0.532183`** | `63` | `0.8693` |

## 2. Interpretation of Tradeoffs
- Increasing `customer_relevance` (`relevance_oriented`, Jaccard similarity `0.7953` vs `balanced`) recovers predictive hit rate (`0.2599 -> 0.2669`) by lowering profit push (`26.82% -> 25.87%`).
- Increasing `profitability + stability` (`business_oriented`, Jaccard `0.8980`) achieves the highest average simulated gross margin (`27.20%`, +`2.20` percentage points above Traditional MBA `25.00%`) while preserving `HR@5 = 0.2613`.
- Increasing `novelty` (`discovery_oriented`, Jaccard `0.8693`) raises mean item novelty (`0.5322` vs `0.5072` Traditional) without collapsing top-5 relevance (`0.2599`).
- Every profile aligns directly with its stated retail objective without erratic ranking instability (`Jaccard` stays cleanly within `0.795–0.898`).
