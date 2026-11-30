# BasketIQ — FP-Growth vs. ECLAT Algorithm Parity Report

**Module:** `ai-service/mining/validation.py` (`compare_fp_growth_vs_eclat`)  
**Artifacts:** `data/artifacts/phase4/basketiq_synthetic/algorithm_comparison.json`, `data/artifacts/phase4/legacy_instacart/algorithm_comparison.json`  

---

## 1. Exact Parity Results (Training Splits Only)

| Dataset / Fixture (`split=train`) | `min_support` / `min_conf` / `min_lift` | FP-Growth Itemsets | ECLAT Itemsets | Matching Itemsets | Discrepancies | FP-Growth Rules | ECLAT Rules | Metric Discrepancies (`tol=1e-12`) | Parity Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `5_transaction_bread_butter_milk` ($N=5$) | `0.40` / `0.10` / `0.0` | **7** | **7** | **7** | `0` | **12** | **12** | `0` | **PASSED** |
| `basketiq_synthetic` ($N=7,620$) | `0.01` / `0.20` / `1.0` | **272** | **272** | **272** | `0` | **164** | **164** | `0` | **PASSED** |
| `legacy_instacart` ($N=225$) | `0.05` / `0.20` / `1.0` | **492** | **492** | **492** | `0` | **1,238** | **1,238** | `0` | **PASSED** |

---

## 2. Boundary Consistency Verification

- Both `fp_growth.py` and `eclat.py` compare exact integer transaction support counts against `effective_min_count = ceil(min_support * N - 1e-12)`.
- Single-item baskets (`516` in `basketiq_synthetic` train split) remain in denominator `N`, preventing inflated support proportions.
- Infinite conviction (`confidence == 1.0`, observed on `legacy_instacart` rules 1 & 2) is represented identically in both algorithms (`conviction = None`, `conviction_is_infinite = True`) with `0` JSON/float discrepancies.
