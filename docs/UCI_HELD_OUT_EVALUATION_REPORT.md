# UCI Online Retail II — Frozen Single-Shot Held-Out Evaluation Report

## 1. Frozen Protocol Verification
- **Experiment ID:** `BASKETIQ-EXP-PHASE9-1-UCI-EXTERNAL`
- **Frozen Configuration Hash:** `5d7161c3aa3d0f62bc20bc04f9e6ae764b6af36fe63a0339c752651ad8a2ef0d`
- **Profitability Policy:** **`UNAVAILABLE`** (zero synthetic costs; normalized BVS renormalized proportionally across `[Association A, Customer Relevance R, Stability S, Novelty N, Temporal T]`).
- **Evaluation Denominator:** `7,904` chronological held-out invoices (`2011-08-19T11:47:00` to `2011-12-09T12:50:00`), `538` singletons explicitly disclosed & excluded -> **`7,366` eligible multi-item test contexts** (`5,860` repeat shoppers, `1,506` cold-start shoppers, `323` guest contexts; `3,317` unique evaluation customer/guest clusters).

## 2. Full Held-Out Performance Matrix (Top-5 & MRR, Unfiltered `n = 7,366`)
| Variant | Avail. | SKU Cov. | HR@5 | NDCG@5 | MRR | Novelty | Est. Margin |
|---|---:|---:|---:|---:|---:|---:|---|
| `popularity_baseline` | `100.0%` | `0.49%` (`23`) | `0.0228` | `0.0148` | `0.0137` | `—` | `UNAVAILABLE` |
| `traditional_0.02` | `52.25%` (`3,849`) | `0.85%` (`40`) | `0.0391` | `0.0309` | `0.0289` | `0.3561` | `UNAVAILABLE` |
| `enhanced_balanced_0.02` | `52.25%` | `0.85%` | `0.0381` | `0.0294` | `0.0274` | `0.3566` | `UNAVAILABLE` |
| `association_plus_stability_0.02` | `52.25%` | `0.85%` | `0.0384` | `0.0299` | `0.0280` | `0.3613` | `UNAVAILABLE` |
| **`traditional_0.015`** | **`67.47%` (`4,970`)** | **`1.52%` (`72`)** | **`0.0634`** | **`0.0507`** | **`0.0477`** | `0.3701` | `UNAVAILABLE` |
| `enhanced_balanced_0.015` | `67.47%` | `1.52%` | `0.0611` | `0.0469` | `0.0436` | `0.3683` | `UNAVAILABLE` |
| `enhanced_relevance_0.015` | `67.47%` | `1.52%` | `0.0608` | `0.0456` | `0.0422` | `0.3598` | `UNAVAILABLE` |
| `enhanced_discovery_0.015` | `67.47%` | `1.52%` | `0.0607` | `0.0463` | `0.0429` | **`0.3777`** | `UNAVAILABLE` |
| `association_plus_stability_0.015` | `67.47%` | `1.52%` | `0.0624` | `0.0491` | `0.0460` | `0.3769` | `UNAVAILABLE` |

## 3. Effective Component Availability & Renormalized Weights (`enhanced_balanced_0.015`)
- **Component Availability Rates:** Association (`A`) `100%`, Customer Relevance (`R`) `75.49%` (cold-start/guest `24.51%`), **Profitability (`P`) `0.00%`**, Stability (`S`) `100%`, Novelty (`N`) `100%`, Temporal (`T`) `100%`.
- **Mean Effective Weights:** `A = 0.3890`, `R = 0.2220`, `P = 0.0000`, `S = 0.1297`, `N = 0.1297`, `T = 0.1297` (strict convex sum `1.000`).
- **Top-5 Re-Ranking Rate vs Traditional:** `58.47%` (`balanced`), `61.69%` (`relevance`), `58.89%` (`discovery`), `53.74%` (`assoc+stability`).

## 4. Honest Scientific Analysis of Findings
1. **Association Rules Outperform Naive Popularity `2.78×`:** Lowering `min_support` from `0.02` -> `0.015` increases availability (`52.25% -> 67.47%`) and jumps `HR@5` `+62.15%` (`0.0391 -> 0.0634`, `p = 0.0005`), beating non-personalized popularity (`0.0228`) by `2.78×`.
2. **Traditional Confidence/Lift Beats Multi-Objective BVS on Raw HR@5 Here:** Uncategorized wholesale repeat-gift buying in late Q3/Q4 `2011` (`4,723` SKUs, zero category labels, zero cost margins) rewards pure rule lift and stability directly: `association_plus_stability_0.015` (`0.0624`, `-1.50%`, `p = 0.3813` NS) essentially matches `traditional_0.015` (`0.0634`), whereas adding Novelty (`N`), uncategorized Customer Relevance (`R`), and Q3-shifted Temporal priors slightly pulls top-5 slots away from exact repeat wholesale matches (`enhanced_balanced_0.015` = `0.0611`, `-3.64%`).
3. **Why Full-Signal BVS Differs on Categorized Retail:** Without ERP margin costs (`P`) and category taxonomy, two core pillars of BVS cannot contribute; where cost/category objectives matter (`BasketIQ Synthetic`), Balanced BVS trades minimal hit variation for `+1.46 pp` proxy margin & `+3.15%` novelty.
