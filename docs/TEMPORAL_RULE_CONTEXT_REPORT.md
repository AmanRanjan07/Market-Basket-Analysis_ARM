# BasketIQ — Temporal Rule Contexts Report (`temporal_rule_contexts.json`)

**Module:** `ai-service/intelligence/temporal.py`  
**Artifact:** `data/artifacts/phase5/basketiq_synthetic/temporal_rule_contexts.json` (`804` contextual rule observations meeting `context_combined_count >= 5`)  

---

## 1. Context-Specific vs. Global Rule Preservation

Phase 4 global metrics (`support`, `confidence`, `lift`) remain completely unchanged. Phase 5 computes context-scoped counts over each context's exact denominator $N(T)$:
- `context_support = context_combined_count / N(T)`
- `context_confidence = context_combined_count / context_antecedent_count`
- `context_lift = context_confidence / (context_consequent_count / N(T))`

---

## 2. Verified Contextual Rule Examples (`basketiq_synthetic` Training Data)

| Context Key | Rule | Ctx Combined | Ctx Conf | Ctx Lift | Global Lift |
| --- | --- | ---: | ---: | ---: | ---: |
| `period:AFTERNOON` | `Classic White Sandwich Bread — 400 g` $\rightarrow$ `Pasteurised Toned Fresh Milk — 500 ml` | `5` | `0.3846` | `9.7700` | `3.8242` |
| `period:MORNING` | `Active Lemon Dishwashing Liquid — 500 ml` $\rightarrow$ `Pine Disinfectant Floor Cleaner — 1 L` | `18` | `0.2857` | `7.9388` | `4.9493` |
| `period:AFTERNOON` | `Assam Strong CTC Black Tea — 250 g` $\rightarrow$ `Pasteurised Toned Fresh Milk — 500 ml` | `33` | `0.2973` | `7.5520` | `3.2995` |
| `period:EVENING` | `Classic White Sandwich Bread — 400 g` $\rightarrow$ `Pasteurised Toned Fresh Milk — 500 ml` | `10` | `0.4167` | `7.1351` | `3.8242` |
| `period:MORNING` | `Refined White Cane Sugar — 1 kg` $\rightarrow$ `Pure Bilona Desi Cow Ghee — 500 ml` | `31` | `0.3263` | `7.1313` | `4.7135` |
| `period:AFTERNOON` | `Crispy Cardamom Tea Rusk — 300 g` $\rightarrow$ `Pasteurised Toned Fresh Milk — 500 ml` | `32` | `0.2712` | `6.8887` | `3.4748` |

*(Contexts below `min_context_transactions = 20` or `min_rule_context_combined_count = 5` are excluded so rare coincidences are not over-interpreted.)*
