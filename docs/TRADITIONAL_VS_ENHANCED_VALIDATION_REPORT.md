# Traditional vs Enhanced MBA Internal Sub-Validation Report

**Evaluation Scope:** Strictly `INTERNAL_TRAINING_SUBVALIDATION_ONLY` inside the `7,620`-order `basketiq_synthetic` training split.  
**Held-Out Test Guard:** `1,905` synthetic test orders & `75` legacy test orders **remain 100% untouched**.  
**Source Artifact:** [validation_results.json](file:///c:/Users/91799/Desktop/mba1/data/artifacts/phase6/basketiq_synthetic/validation_results.json).

## 1. Chronological Sub-Split Integrity
- `sub_train`: first `6,096` training orders (`max _ts_utc <= sub_val_min_ts`, strict chronological disjointness verified `True`).
- `sub_val`: last `1,524` chronological training orders (`1,435` multi-item baskets evaluated via unbiased cyclic deterministic holdout).
- All FP-Growth rules (`min_support = 0.01` -> `183` rules; `min_support = 0.005` -> `543` rules), customer profiles, RFM segments, temporal ratios, rule stability, novelty, and normalization bounds were fitted **exclusively inside `sub_train` (`6,096` orders)**.

## 2. Head-to-Head Results on Identical Candidate Pools
| Setting | Rules | Availability (`covered/1435`) | Overall `HR@3 / HR@5 / HR@10` | Cond. `HR@5` | Overall `NDCG@5` | Overall `MRR` | Est. Gross Margin % | Mean Novelty | Top-5 Rerank % |
|---|---|---|---|---|---|---|---|---|---|
| `Traditional (0.01)` | `183` | `68.99%` (`990`) | `0.1143 / 0.1721 / 0.2118` | `0.2495` | `0.1071` | `0.0921` | `24.37%` | `0.4899` | `0.0%` |
| `Enhanced Balanced (0.01)` | `183` | `68.99%` (`990`) | `0.1017 / 0.1568 / 0.2070` | `0.2273` | `0.0954` | `0.0835` | **`25.93%`** | **`0.5002`** | **`87.27%`** |
| `Traditional (0.005)` | `543` | `93.45%` (`1341`) | `0.1819 / 0.2746 / 0.3436` | `0.2938` | `0.1661` | `0.1422` | `25.00%` | `0.5072` | `0.0%` |
| `Enhanced Balanced (0.005)` | `543` | `93.45%` (`1341`) | `0.1707 / 0.2599 / 0.3373` | `0.2782` | `0.1568` | `0.1364` | **`26.82%`** | **`0.5210`** | **`93.74%`** |

## 3. Honest Empirical Findings
1. **Availability Impact of `min_support = 0.005`:** Lowering support from `0.01` to `0.005` increases rule-backed basket coverage from `68.99% -> 93.45%` (`+24.46` percentage points) and overall `HR@5` from `0.1721 -> 0.2746`.
2. **Genuine Multi-Objective Tradeoff:** Compared with confidence-first Traditional MBA on the exact same `543` candidate pool, `Enhanced Balanced` reranks `93.74%` of Top-5 baskets, increasing mean simulated unit margin (`25.00% -> 26.82%`) and novelty (`0.5072 -> 0.5210`) at a modest `-0.0146` shift in single-item `HR@5` (`0.2746 -> 0.2599`). Notice in `Legacy Instacart` (`225` orders), missing dates/costs preclude sub-validation (`NOT_APPLICABLE_MISSING_TIMESTAMPS_AND_SMALL_N`).
