# BasketIQ Phase 8 — Catalogue Grounding Methodology (`docs/CATALOGUE_GROUNDING_METHODOLOGY.md`)

**Modules:** `ai-service/assistant_engine/matching.py`, `backend/.../InternalCatalogueController.java`

1. **Authoritative Source Only:** No LLM output is permitted to introduce product IDs, SKUs, prices, or stock levels. All product facts originate from Spring Boot's `/api/internal/products/catalogue` (backed by MySQL/H2 `ProductRepository`), sanitized via `ProductService.sanitizeForCustomer()`.
2. **Eligibility Pre-Filtering:**
   - Candidate must pass `active == true` and `stockQuantity > 0`. Matches that fail stock/active checks return `matchStatus="OUT_OF_STOCK"` (`matchedProduct=None`, `selected=False`).
   - Food and dietary constraints (`vegetarian`, `vegan`, `gluten_free`) are strictly applied before ranking.
   - Incompatible unit dimensions (`MASS` vs `VOLUME` without density rule) reject the candidate rather than coercing silently.
3. **Deterministic Weighted Ranking (`MIN_MATCH_SCORE = 0.42`):**
   - Weighted combination of concept token/synonym hit, exact category match (`+0.25`), exact subcategory match (`+0.25`), pack adequacy bonus (`+0.07` when 1 pack covers need), and subtle pack-cost tie-breaker favoring appropriately sized starter packs over 5 kg bulk defaults for small recipes.
4. **Honest Unmatched Behavior:**
   - Any ingredient below `0.42` (or missing fresh produce like `fresh garlic`, `fresh lemon`, or unavailable proteins like `chicken` / `salmon`) returns `matchStatus="UNMATCHED"`, `pricePerPack=None`, `lineCost=0.0`, `inStock=False`, `selected=False`, and `unmatchedItems` disclosure.
