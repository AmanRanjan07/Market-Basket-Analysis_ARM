# BasketIQ — Recommendation Explainability & Provenance Spec

**Module:** `ai-service/mining/service.py` (`format_rule_explanation`)  
**UI Consumption:** `ProductDetailPage.jsx`, `CartDrawer.jsx`, `AdminRuleInspector.jsx`  

---

## 1. Rule Traceability Payload

Every Phase 4 association recommendation includes complete mathematical and provenance traceability:
- `ruleId` (`RULE-FPG-...` / `RULE-ECL-...`)
- `algorithm` (`fp_growth` or `eclat`)
- `datasetId` (`basketiq_synthetic` or `legacy_instacart`)
- `isSynthetic` (`true` for Datasets A & C)
- `antecedents` / `antecedentNames`, `consequents` / `consequentNames`
- Exact metrics: `support`, `confidence`, `lift`, `leverage`, `conviction`, `convictionIsInfinite`, `combinedSupportCount`, `totalTrainingTransactions`, `supportingRuleCount`

---

## 2. Provenance-Honest Natural Language Template

- **Synthetic Datasets (`is_synthetic = true`):**
  > `"In the simulated BasketIQ training dataset (basketiq_synthetic), 36.0% of baskets containing Active Lemon Dishwashing Liquid — 500 ml also contained Heavy Duty Kitchen Scrub Pads (3) — 3 pcs (Lift 2.43, Support 0.0163, 124/7620 training orders)."`
- Prohibited claims strictly avoided: no `"Popular among customers like you"` (before Phase 5 segmentation), no causal wording (`"causes"`), and no representation of synthetic baskets as real consumer behaviour.
