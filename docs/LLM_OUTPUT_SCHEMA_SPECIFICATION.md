# BasketIQ Phase 8 — LLM Output Schema Specification (`docs/LLM_OUTPUT_SCHEMA_SPECIFICATION.md`)

**Schema:** `StructuredLlmPlan` (`ai-service/assistant_engine/schemas.py`)

When an LLM provider (`GeminiProviderAdapter` or `MockGeminiProvider`) responds, it outputs structured JSON adhering strictly to `StructuredLlmPlan` (never raw SKU IDs or prices):

```json
{
  "intent": "BUDGET_MEAL_PLANNING",
  "dishes": ["Paneer Butter Masala"],
  "servings": 4,
  "budget": 500.0,
  "budgetMode": "strict",
  "dietaryPreferences": ["vegetarian"],
  "excludeItems": ["salt", "turmeric"],
  "targetProductTerms": [],
  "pruneOptional": false,
  "ingredients": [
    {
      "name": "Fresh Malai Paneer",
      "quantityValue": 300.0,
      "quantityUnit": "g",
      "displayQuantity": "300 g",
      "required": true,
      "isPantryStaple": false
    }
  ],
  "assistantSummary": "Grounded ingredient plan prepared for Paneer Butter Masala."
}
```

Any extra keys (`price`, `costPrice`, `skus`, `totalAmount`) injected by adversarial prompts or hallucinating outputs are dropped by `validate_structured_llm_output()` prior to Pydantic validation. Malformed responses automatically trigger deterministic offline fallback.
