# Customer Relevance (`R`) Scoring Methodology

Implemented in [customer_relevance.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/customer_relevance.py).

## 1. History Tier & Bayesian Shrinkage
Every request resolves customer history strictly from Phase 5 training intelligence or JWT-authenticated `app_user:<id>` state:
- **`NO_HISTORY` (`total_orders == 0`):** Returns `available = False, score = None, reason = "NO_CUSTOMER_HISTORY"`. Triggers BVS weight renormalization and prevents hallucinating personalization.
- **`LIMITED_HISTORY` (`1 <= total_orders < 5`):** Applies shrinkage factor $\lambda(n) = \dfrac{n}{n + k}$ with $k = 3$ so 1–2 casual orders gently blend toward zero confidence instead of dominating ranking.
- **`ESTABLISHED_HISTORY` (`total_orders >= 5`):** Full confidence weight $\lambda = 1.0$.

## 2. Non-Redundant Feature Signals
To prevent multi-SKU inflation or double counting recency inside repeat frequency:
1. **Raw Product Order Frequency (`rel_w_product = 0.35`):** `customer_order_frequency = orders_with_b / total_orders`.
2. **Distinct-Order Category Penetration (`rel_w_category = 0.30`):** Distinct fraction of customer's orders containing category of `b`.
3. **RFM Segment Preference (`rel_w_segment = 0.20`):** Segment-level penetration of `b` normalized by the segment's maximum product penetration (`segment_penetration / max_segment_penetration`).
4. **Standalone Recency Signal (`rel_w_recency = 0.15`):** `recency_decay_weight` (30-day half-life exponential decay), neutral (`available` but unweighted bias avoided) when calendar dates are absent.

$$\text{raw}_R = 0.35 R_{\text{prod}} + 0.30 R_{\text{cat}} + 0.20 R_{\text{seg}} + 0.15 R_{\text{rec}}$$
$$R = \text{clip}_{[0, 1]}(\lambda(n) \cdot \text{raw}_R)$$
