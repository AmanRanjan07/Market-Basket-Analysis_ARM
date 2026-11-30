# BasketIQ Phase 8 — Assistant Evaluation Framework (`docs/ASSISTANT_EVALUATION_FRAMEWORK.md`)

**Fixtures:** `data/eval/phase8_assistant_fixtures.json`  
**Runner:** `ai-service/assistant_engine/evaluation.py` (`run_phase8_evaluation()`)

1. **Strict Phase 9 Dataset Isolation:** Evaluation fixtures operate strictly over the 180-SKU product catalogue semantics and controlled conversation cases. Held-out Phase 9 transaction splits (`1,905` synthetic and `75` legacy test orders) remain completely untouched.
2. **Ingredient Grounding Precision & Recall (`12` curated positive & negative traps):**
   - Positives (`7` cases): `salt`, `namak`, `cooking oil`, `haldi powder`, `fresh milk`, `butter`, `bath soap`.
   - Negatives (`5` cases): `fresh garlic` (must not match Chilli Garlic Sauce), `fresh lemon` (must not match Dishwash Liquid/Iced Tea), `fresh salmon fillet`, `whole wheat chakki atta` (`gluten_free`), `farm fresh brown eggs` (`vegetarian`).
3. **Conversational, Budget, Security & MBA Compliance (`5` multi-intent scenarios):**
   - Strict budget meal planning (`BUDGET_MEAL_PLANNING` + separated `smartAdditions`), comparison (`PRODUCT_COMPARISON`), dietary planning (`DIETARY_PREFERENCE_PLANNING`), cart gap completion (`CART_GAP_COMPLETION` with live MBA SKUs), and prompt-injection blocking (`POLICY_BLOCKED`).
