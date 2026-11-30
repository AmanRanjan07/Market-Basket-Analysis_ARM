# BasketIQ — Traditional Market Basket Analysis Baseline (`service.py`)

**Modules:** `ai-service/mining/rule_index.py`, `ai-service/mining/service.py` (`TraditionalMBAService`)  
**Spring Boot Bridge:** `RecommendationController.java` + `AiServiceProxy.java`  

---

## 1. Execution & Ranking Pipeline (Phase 4 Scope)

1. **Identity Resolution:** Convert active DB product SKUs (`BIQ-001`..`BIQ-180`) cleanly to canonical identifiers (`basketiq:<sku>`). Legacy IDs remain strictly isolated (`legacy_instacart:*`).
2. **Indexed Antecedent Lookup:** `RuleIndex.match_basket` uses `by_antecedent_item` inverted lists to retrieve candidate rules without full rule-table scans and checks `antecedent <= basket_set` and `not consequent <= basket_set`.
3. **Candidate Filtering:** Exclude items already in the cart/product page and filter consequents against active, in-stock catalogue SKUs (`ProductService.getActiveProductBySku`).
4. **Deduplication & Traditional Ranking Policy:**
   - Multiple rules pointing to the same consequent SKU are deduplicated by selecting the strongest rule sorted strictly by:
     $$(\text{confidence} \downarrow,\; \text{lift} \downarrow,\; \text{support} \downarrow,\; \text{rule\_id} \uparrow)$$
   - `supportingRuleCount` is retained transparently.
5. **Graceful Honest Fallback:** If no qualifying association rule exists for a viewed SKU or FastAPI is offline, `/api/recommendations/products/{id}` falls back to active same-category items with `isAssociationRule = false`, `metricsAvailable = false`, and `null` support/confidence/lift. Zero metrics are ever fabricated.

> *Deliberately omitted until Phases 5–6:* Customer segmentation, customer relevance scoring, temporal weighting, product profitability, association stability, recommendation novelty, and composite Business Value Score (BVS).
