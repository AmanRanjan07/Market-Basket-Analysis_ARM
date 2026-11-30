# BasketIQ Phase 9 — Final Data Leakage Audit (`docs/FINAL_DATA_LEAKAGE_AUDIT.md`)

**Audit Date:** 2026-11-26  
**Audit Script:** `ai-service/research_eval/leakage_audit.py`  
**Overall Verdict:** **`PASSED`** — zero training/validation/test overlap detected before evaluation.

---

## 1. Pre-Evaluation Verification Checklist

| Verification Item | `basketiq_synthetic` (Dataset C) | `legacy_instacart` (Dataset A) |
|---|---|---|
| Train / Held-Out Split Counts | `7,620` train / `1,905` held-out | `225` train / `75` held-out |
| Overlapping `canonical_transaction_id` | **`0`** | **`0`** |
| Temporal / Sequence Separation | Strict `max(train_ts) < min(test_ts)` | Strict `max(train_order_no) < min(test_order_no)` per user |
| Phase 4 Training Split Match | `7,620` train, `1,905` test excluded | `225` train, `75` test excluded |
| Phase 5 Profile Orders Sum | `7,620` orders summed across `954` profiles | `225` orders summed across `75` profiles |
| Phase 6 Held-Out Status | `UNTOUCHED_STRICTLY_RESERVED_FOR_FINAL_PHASE_EVALUATION` | `UNTOUCHED_STRICTLY_RESERVED_FOR_FINAL_PHASE_EVALUATION` |
| Consistent `training_split_hash` | `c530ec489647aa44...` (identical across P4–P6) | `c71ff4b1a38f8362...` (identical across P4–P6) |

## 2. Target Isolation & Feature Integrity
- Every Phase 6 validation result (`6,096` sub-train / `1,524` sub-val) was generated without accessing the `1,905` synthetic or `75` legacy test orders.
- During held-out test scoring, each target item `target_cpid` is strictly removed from `query_basket`, customer relevance/novelty/popularity/rules/stability use training-only statistics, and cold-start test customers (`customer_id` absent from training profiles) receive strict `NO_HISTORY` treatment.
