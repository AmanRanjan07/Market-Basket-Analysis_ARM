# BasketIQ Phase 9 — Final Experimental Protocol (`docs/FINAL_EXPERIMENTAL_PROTOCOL.md`)

**Experiment ID:** `BASKETIQ-EXP-PHASE9-FINAL`  
**Status:** Frozen cleanly prior to any held-out test transaction access (`FROZEN_BEFORE_HELD_OUT_TEST_ACCESS`).  
**Frozen Configuration Hash:** `4e3fb4b24d4f5c10502df7fde3ea3311cc335e6bc8d260d4c81aee4df618574e`  
**Artifact:** [frozen_experimental_protocol.json](file:///c:/Users/91799/Desktop/mba1/data/artifacts/phase9/frozen_experimental_protocol.json)

---

## 1. Frozen Training & Held-Out Test Partitions

| Dataset |provenance| Split Strategy | Training Count | Held-Out Test Count | Key Limitation |
|---|---|---|---|---|---|
| `basketiq_synthetic` (Dataset C) | Reproducible Indian retail simulation | Chronological Timestamp Split | `7,620` | `1,905` | Synthetic simulation & demo cost prices (`SYNTHETIC_DEMO`) |
| `legacy_instacart` (Dataset A) | Legacy synthetic Instacart-format | Per-Customer Latest Order Sequence | `225` | `75` | No calendar dates or prices/costs; exploratory ($n=75$) |
| External Public Dataset (Dataset B) | Unavailable locally | Deferred pending approval | `N/A` | `N/A` | Documented transparently as external generalization gap |

---

## 2. Frozen Baseline, Ablation & Sensitivity Configurations

- **Candidate Thresholds:** `basketiq_synthetic` at `min_support ∈ {0.01, 0.005}`, `min_confidence = 0.20`, `min_lift = 1.0`; `legacy_instacart` at `min_support = 0.05`.
- **Fair Pool Rule:** Traditional MBA (`confidence DESC, lift DESC, support DESC`) and all Enhanced MBA variants operate over identical eligible rule-derived candidate pools at each support threshold. Popularity baseline ranks by descending frequency strictly within training transactions (`100%` availability denominator comparator).
- **Preserved BVS Weight Profiles (`scoring_config.json`):**
  - `balanced`: `A=0.30, R=0.25, P=0.15, S=0.10, N=0.10, T=0.10` (`config_hash: 28a237094af885e8`)
  - `relevance_oriented`: `A=0.30, R=0.40, P=0.05, S=0.10, N=0.05, T=0.10` (`802c55773a3485a8`)
  - `business_oriented`: `A=0.30, R=0.20, P=0.25, S=0.15, N=0.05, T=0.05` (`25e8936e5a57c259`)
  - `discovery_oriented`: `A=0.30, R=0.20, P=0.10, S=0.10, N=0.20, T=0.10` (`a32b9d6e1f47f1a3`)
  - `A_plus_S`: `A=0.75, S=0.25` (normalized `[0.30, 0.10]`).

---

## 3. Masking Rule, Inclusion Criteria & Statistical Protocol

- **Inclusion Criteria:** Multi-item test baskets ($\text{distinct\_items} \ge 2$). Singleton baskets are counted explicitly and excluded cleanly from masked completion.
- **Masking Rule:** Deterministic cyclic single-item holdout `held_idx = eval_idx % len(sorted_distinct_items)` ordered by timestamp & transaction ID.
- **Metrics:** `Precision@K`, `Recall@K`, `HitRate@K`, `NDCG@K` ($K \in \{3, 5, 10\}$), `MRR`, Recommendation Availability, SKU Coverage, Category Coverage, plus mean Top-5 Est. Gross Margin %, Est. Unit Gross Profit (₹), Novelty, Stability, Customer Relevance, Temporal Relevance, and Composite BVS. Both **Overall (all eligible)** and **Conditional-on-Recommendation** metrics are reported.
- **Statistical Uncertainty:** Seeded (`20261126`) **customer-level cluster bootstrap** ($B = 2{,}000$ replicates) and paired customer sign-flip permutation test ($\alpha = 0.05$).
