# Temporal Relevance (`T`) Scoring Methodology

Implemented in [temporal_relevance.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/temporal_relevance.py), consuming Phase 5 `Asia/Kolkata` temporal artifacts.

## 1. Bounded Monotonic Ratio Transformation
In Phase 5 (`temporal_product_affinity.json` and `temporal_rule_contexts.json`), contextual affinity ratio $r_{\text{prod}} = P(b \mid c) / P(b)$ and context rule lift $r_{\text{rule}} = \text{lift}(X \to b \mid c)$ can span `[0, +inf)`. Interpreting a ratio directly as a probability or hard min-max scaling by extreme outliers distorts neutral independence ($r = 1.0$).

Phase 6 therefore uses the smooth bounded rational map:
$$f(r) = \frac{\max(0, r)}{\max(0, r) + 1} \in [0, 1)$$
- $r = 0.0 \implies f(0) = 0.00$
- $r = 1.0 \implies f(1) = \mathbf{0.50}$ (exact neutral independence center)
- $r = 3.0 \implies f(3) = 0.75$
- $r = 4.0 \implies f(4) = 0.80$

## 2. Dual Evidence Aggregation & Availability
Given active context key $c$ (e.g., `period:MORNING`, `period:EVENING`, `weekend:WEEKEND`):
- Both `product_affinity_ratio` and `context_rule_lift` have `evidence_sufficient = True`:
  $$T = 0.70 \cdot f(r_{\text{prod}}) + 0.30 \cdot f(r_{\text{rule}})$$
- Only product context ratio sufficient: $T = f(r_{\text{prod}})$.
- Only rule context lift sufficient: $T = f(r_{\text{rule}})$.
- Missing context or insufficient contextual counts: returns `available = False, score = None` cleanly (weights renormalized).

Across `basketiq_synthetic`, `5,530` product-context entries (`period`, `day_of_week`, `weekend`, `season`, `quarter`, `month`) are indexed in `temporal_relevance_metadata.json`.
