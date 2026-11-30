# BasketIQ Phase 8 — Safe Ingredient Substitution Policy (`docs/SAFE_INGREDIENT_SUBSTITUTION_POLICY.md`)

**Module:** `ai-service/assistant_engine/substitutions.py`

## Core Safety Rules
1. **Semantic & Category Fidelity:** Substitutes (`find_safe_substitutes`) only match products sharing the same canonical concept (`CONCEPT_RULES`) or compatible edible `subcategory` (`Oils`, `Flours`, `Paneer`, `Rice`, `Salts`).
2. **Strict Separation from Association Rules:** BasketIQ **never** substitutes ingredients using Phase 6 Market Basket Analysis co-occurrence (`enhanced_mba_service`). High co-occurrence pairs (e.g., Dal + Rice or Butter + Bread) are complementary additions, not culinary replacements.
3. **Dietary & Budget Enforcement:** Candidates violating `vegetarian`, `vegan`, or `gluten_free` preferences or `NON_FOOD` exclusions are rejected, and optional `max_price` filtering helps keep swap proposals within user budget constraints.
4. **Honesty When No Safe Swap Exists:** Missing proteins or produce categories (`chicken`, `fresh garlic`) do not get padded with sauces or snacks; they remain honestly `UNMATCHED`.
