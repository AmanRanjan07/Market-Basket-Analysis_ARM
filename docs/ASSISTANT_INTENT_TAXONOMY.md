# BasketIQ Phase 8 — Assistant Intent Taxonomy (`docs/ASSISTANT_INTENT_TAXONOMY.md`)

All user requests route into 15 retail intents (plus explicit `POLICY_BLOCKED` guard) defined in `ai-service/assistant_engine/schemas.py` (`AssistantIntent`):

| # | Intent Enum | Trigger Pattern / Purpose | Primary Module(s) |
|---|---|---|---|
| 1 | `PRODUCT_SEARCH` | General product discovery in active inventory | `matching.search_catalogue_products` |
| 2 | `PRODUCT_COMPARISON` | Side-by-side price/pack/stock comparison (`compare`, `vs`) | `service.py` + `AssistantProductResults` |
| 3 | `AVAILABILITY_PRICE_CHECK` | Live stock/price check (`price of`, `in stock`) | `tools.search_products` |
| 4 | `INGREDIENT_SUBSTITUTION` | Dietary/price/stock-safe alternative lookup (`substitute`, `swap`) | `substitutions.find_safe_substitutes` |
| 5 | `MEAL_TO_CART_SINGLE` | Single Indian or supermarket dish ingredient grounding | `recipes.py` + `matching.py` |
| 6 | `MEAL_TO_CART_MULTI` | Multi-dish plan merging compatible ingredients pre-ceiling | `matching.aggregate_demands` |
| 7 | `BUDGET_MEAL_PLANNING` | Meal plan calibrated against ₹ target (`under ₹500`) | `budget.optimize_lines_for_budget` |
| 8 | `BUDGET_OPTIMIZATION` | Multi-turn budget reduction on active draft proposal | `budget.py` + `conversation.py` |
| 9 | `PANTRY_EXCLUSION_REFINEMENT` | Excluding pantry items already owned (`I already have salt...`) | `conversation.py` + `matching.py` |
| 10 | `SERVINGS_SCALING` | Rescaling active proposal (`Make it for 5 people`) | `service._resolve_session_demands` |
| 11 | `CART_GAP_COMPLETION` | Complementary pairings based on active basket (`go with my basket`) | `mba_bridge.get_smart_basket_additions` |
| 12 | `RECOMMENDATION_EXPLANATION` | Rule/BVS provenance explanation (`Why this?`) | `mba_bridge.explain_sku_recommendation` |
| 13 | `DIETARY_PREFERENCE_PLANNING` | Vegetarian / vegan / gluten-free filtered meal & snack planning | `normalization.is_food_compatible` |
| 14 | `PROPOSAL_REVISION_CONFIRMATION` | Pruning optional items (`Remove the optional items`) | `proposals.py` |
| 15 | `GREETING_CAPABILITIES` | Onboarding & capability summary | `service.py` |
| Guard | `POLICY_BLOCKED` | Prompt-injection, SQL/tool abuse, or confidential margin requests | `security.inspect_user_message` |
