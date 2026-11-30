# BasketIQ — Recommendation Threshold Coverage Investigation (`coverage_investigation.json`)

**Module:** `ai-service/intelligence/coverage_investigation.py`  
**Leakage Policy:** Evaluated on full training (`7,620` orders) + chronological 80/20 **internal training sub-validation** (`6,096` sub-train / `1,524` sub-val orders; `1,435` multi-item sub-val orders). All `1,905` held-out test orders remain completely untouched.

---

## 1. Granular Coverage Breakdown (`basketiq_synthetic`, `180` SKUs, `min_confidence = 0.20`, `min_lift = 1.0`)

| Metric | Phase 4 Baseline (`min_sup = 0.01`, `min_cnt = 77`) | Candidate (`min_sup = 0.005`, `min_cnt = 39`) |
| --- | ---: | ---: |
| Runtime (sec) | `0.2593s` | `0.3604s` |
| Frequent Itemsets | `272` | `798` |
| Association Rules | `164` (`0` multi-antecedent) | `526` (`37` multi-antecedent) |
| Aisles Represented (`/10`) | `8` | `10` |
| Distinct SKUs in **Any** Rule (`/180`) | `37` (`20.56%`) | `105` (`58.33%`) |
| Distinct SKUs as **Antecedent** | `34` | `102` |
| Distinct SKUs as **Consequent** | `30` (`16.67%`) | `62` (`34.44%`) |
| Baskets Matching $\ge 1$ Antecedent | `67.65%` | `97.02%` |
| Baskets Receiving $\ge 1$ **Eligible Non-Basket** Rec | `65.71%` | `96.78%` |
| Sub-Validation Recommendation Provision Rate (`N_val = 1,435`) | `70.87%` | `94.91%` |
| Sub-Validation **HitRate@3** (Internal Leave-One-Out Check) | `10.03%` | **`16.45%`** |

---

## 2. Recommendation for Phase 6 / 9

Lowering `min_support` from `0.01` to `0.005` raises consequent SKU diversity from `30` to `62` SKUs (`10/10` supermarket aisles represented instead of `8/10`), adds `37` multi-item antecedent rules, and lifts internal sub-validation `HitRate@3` from `10.03%` to `16.45%` while keeping runtime fast (`0.36s`) and every rule backed by at least `39` co-occurrences (`mean_conf = 0.2480`). Phase 4's `0.01` baseline remains preserved cleanly, and Phase 6/9 should evaluate both `0.01` and `0.005` alongside BVS re-ranking.
