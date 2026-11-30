# BasketIQ Phase 8 — Assistant UX Design (`docs/ASSISTANT_UX_DESIGN.md`)

**Components:** `frontend/src/components/AiAssistantDrawer.jsx`, `frontend/src/components/assistant/{AssistantMealPlanCard,AssistantProductResults,AssistantSmartAdditions}.jsx`

1. **Cohesive BasketIQ Design System:** Built cleanly inside the Phase 7 palette (`#10271F` deep green header/CTAs, `#A3E635` lime spark accent, `#FAFAF5` warm ivory surface, `#18201B` charcoal typography) with zero generic purple gradients or mismatched templates.
2. **Accessible Modal Drawer:** Full `role="dialog"`, `aria-modal="true"`, `aria-labelledby="basketiq-assistant-title"`, Escape-key dismissal, background body scroll lock (`document.body.style.overflow = 'hidden'`), initial focus on composer input, and focus restoration upon close.
3. **Unified Discovery & Planning Experience:**
   - **Smart Assistant** tab with 5 interactive one-click prompt pills, plain-text sanitized multi-turn stream, side-by-side comparison tables, inline meal cards, warning/fallback notices, and **New Chat** reset.
   - **Meal-to-Cart Builder** tab with servings (`1–8`), ₹ budget input, `Strict` vs `Flexible` mode, dietary selector (`Standard`, `Vegetarian`, `Gluten-Free`), pantry toggles, pack `+`/`-` steppers, alternative swap chips, delivery progress bar, and explicit 2-step **Review & Add -> Confirm & Add** cart confirmation.
   - **Optional Smart Basket Additions** clearly separated beneath meal plans with interactive `"Why this?"` BVS rule disclosures.
