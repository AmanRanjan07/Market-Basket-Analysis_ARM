# End-to-End Recommendation Ranking & Filtering Pipeline

Implemented across [candidates.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/candidates.py) and [ranking.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/ranking.py).

## 1. Execution Sequence (Inference-Time Query)
1. **Resolve Basket & Active Namespace:** Map `BIQ-xxx` SKUs cleanly to `basketiq:BIQ-xxx` (or `instacart:<id>` on `legacy_instacart`), deduplicating items while preserving set integrity.
2. **Candidate Rule Filtering (`candidates.py`):**
   - Full antecedent subset satisfied: `set(rule.antecedent) <= set(basket)`.
   - Strict singleton consequent: `len(rule.consequent) == 1`.
   - Exclude items already inside the cart (`consequent not in basket`).
   - Enforce dataset namespace match, catalogue membership, and `active_skus` / in-stock checks.
   - Group matching rules by consequent SKU and elect a deterministic primary rule (`-confidence, -lift, -support, rule_id`) without ever summing overlapping confidences.
3. **Cold-Start vs Personalized Routing:** Resolve customer ID strictly via server-verified JWT `app_user:<id>` (public endpoints) or admin-selected synthetic archetype (`Admin` compare endpoint). Unknown/guest shoppers cleanly become `NO_HISTORY` / `cold_start_contextual`.
4. **Independent Component Evaluation:** Compute `(A, R, P, S, N, T)` via frozen training parameters.
5. **Composite Scoring & Renormalization:** Aggregate active signals into `BVS` and `bvs100`.
6. **Deterministic Tie-Breaking Sort:**
   - `enhanced_mba` / `cold_start_contextual`: `(-BVS, -primary_confidence, -combined_support_count, canonical_product_id)`
   - `traditional_mba`: `(-confidence, -lift, -support, canonical_product_id)`
7. **Privacy Stripping & Response Construction:** Strip `costPrice`, `costPriceSource`, `profitabilityDetails`, and `adminBreakdown` whenever `includeAdminBreakdown == False`.
