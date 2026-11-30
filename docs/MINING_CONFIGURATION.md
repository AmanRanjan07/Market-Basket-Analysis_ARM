# BasketIQ — Mining Configuration & Safeguards (`config.py`)

**Module:** `ai-service/mining/config.py` (`MiningConfig`)  

---

## 1. Validated Parameters & Constraints

| Parameter | Type / Constraints | Default (`basketiq_synthetic`) | Purpose |
| --- | --- | --- | --- |
| `algorithm` | Allowlist: `fp_growth` \| `eclat` | `fp_growth` | Selects mining implementation cleanly |
| `dataset_id` | Safe token / allowlist (`basketiq_synthetic`, `legacy_instacart`) | `basketiq_synthetic` | Prevents path traversal and dataset mixing |
| `split_name` | Must equal `"train"` | `"train"` | Enforces anti-leakage (refuses `"test"`) |
| `min_support` | Float `(0.0, 1.0]` | `0.01` (`0.05` on `legacy_instacart`) | Minimum frequent-itemset proportion |
| `min_support_count` | Optional Int `>= 1` | `None` (effective `77` on 7,620 train orders) | Optional explicit integer minimum |
| `min_confidence` | Float `[0.0, 1.0]` | `0.20` | Minimum rule conditional probability |
| `min_lift` | Float `>= 0.0` | `1.0` | Excludes negative-dependence rules by default |
| `max_itemset_length` | Int `[1, 10]` | `3` | Caps itemset cardinality for laptop efficiency |
| `max_antecedent_length` | Int `[1, max_itemset_length - 1]` | `2` | Allows 1- and 2-item antecedents cleanly |
| `max_consequent_length` | Int `[1, 5]` | `1` | Single-item consequent recommendations |
| `max_rules` | Optional Int `[1, 100000]` | `5000` | Caps output list with explicit `rules_truncated` flag |
| `max_candidates` | Int `[100, 2000000]` | `250000` | Guards ECLAT recursion against combinatorial explosion |

> **Threshold Selection Rationale:** `min_support = 0.01, min_confidence = 0.20, min_lift = 1.0` yields `272` frequent itemsets and `164` rules (`0` truncation) over `7,620` training baskets across the 180-SKU BasketIQ store, keeping every generated rule statistically backed by at least `77` orders (`mean lift = 3.8896`). See [THRESHOLD_SENSITIVITY_REPORT.md](./THRESHOLD_SENSITIVITY_REPORT.md) for trade-offs down to `0.005`.
