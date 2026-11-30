# BasketIQ — Live Dynamic Customer Intelligence (Phase 12)

**Status:** `VERIFIED END-TO-END` (via `RecommendationController.java` + `ai-service/enhanced_mba/service.py` + `Phase12DynamicIntelligenceAndLifecycleTest.java` + `test_phase12_dynamic_and_lifecycle.py`)

---

## 1. Architecture & Identity Flow

1. **Authenticated Principal Derivation:**  
   `RecommendationController.java` (`buildLiveCustomerHistory(UserPrincipal principal)`) derives `canonicalCustomerId = "app_user:" + principal.getId()` strictly from the verified Spring Security JWT principal—never from client-supplied payloads.
2. **Eligible Transaction Filtering:**  
   Only `CONFIRMED`, `SHIPPED`, and `DELIVERED` orders are included. `CANCELLED`, `PAYMENT_FAILED`, `PENDING_PAYMENT`, `REFUNDED`, and `RETURNED` orders are excluded.
3. **Zero-PII Behavioral Payload:**  
   `RecommendationController` sends a minimal `liveCustomerHistory` object (`eligibleOrdersCount`, `totalSpend`, `daysSinceLastOrder`, `productHistory[]`, `categoryHistory[]`) to `POST /enhanced-mba/recommend` (`X-Internal-Secret` protected).
4. **Dynamic Feature Computation (`enhanced_mba/service.py`):**  
   `_build_live_customer_context(...)` computes:
   - `historyTier`: `NO_HISTORY` (`0`), `LIMITED_HISTORY` (`1..4`), `ESTABLISHED_HISTORY` (`>= 5`)
   - `customer_order_frequency` & `recency_decay_weight` (`0.5 ** (days / 30.0)`)
   - `basket_penetration` per category
   - `r_score` (1–5) from `daysSinceLastOrder`
   These feed `compute_customer_relevance()` (`R`, weight `0.25`) and `compute_novelty_score()` (`N`, weight `0.10`) alongside `A=0.30, P=0.15, S=0.10, T=0.10`.
5. **Empty-Cart Personalized Seeding:**  
   In `GET /api/recommendations/personalized`, if the shopper's current cart is empty (`basketSkus.isEmpty()`) and `eligibleOrdersCount > 0`, up to 3 recently purchased `BIQ-*` SKUs seed the Enhanced MBA query (`mode = "enhanced_mba"`); shoppers with `0` completed orders cleanly use `popularity_fallback`.
