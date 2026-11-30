# BasketIQ Phase 8 — Intelligent Shopping Assistant Architecture (`docs/INTELLIGENT_ASSISTANT_ARCHITECTURE.md`)

**Brand:** BasketIQ (*"Smarter baskets. Better decisions."*)  
**Codebase:** `ai-service/assistant_engine/` + `backend/src/main/java/com/smartgrocery/ai/` + `frontend/src/components/AiAssistantDrawer.jsx`

---

## 1. Hybrid Neuro-Symbolic Architecture

BasketIQ separates **natural-language intent & recipe understanding** from **deterministic retail truth and mathematical verification**:

1. **Frontend Presentation (`AiAssistantDrawer.jsx`, `AssistantMealPlanCard.jsx`, `AssistantProductResults.jsx`, `AssistantSmartAdditions.jsx`):**
   - Renders accessible dialog (`role="dialog"`, `aria-modal="true"`, Escape dismissal, scroll lock, focus restoration).
   - Displays plain-text conversational replies plus interactive structured cards, never mutating the cart automatically.
2. **Spring Boot Security & Revalidation Boundary (`AiController.java`, `AiServiceProxy.java`, `InternalCatalogueController.java`):**
   - Derives `customerScope` (`app_user:<id>` or SHA-256 guest digest) and verified `cartSkus` from authenticated JWT principal / DB cart.
   - Serves sanitized `/api/internal/products/catalogue` (strictly stripping `costPrice` and `costPriceSource`).
   - Revalidates active flags, stock counts, and idempotency before calling `CartService.addToCart` on explicit confirmation.
3. **Python FastAPI Assistant Engine (`ai-service/assistant_engine/`):**
   - `security.py`: Prompt-injection screening & output JSON validation.
   - `providers.py`: `GeminiProviderAdapter` (via `langchain_google_genai.ChatGoogleGenerativeAI`), `MockGeminiProvider`, and `DeterministicOfflineProvider` fallback.
   - `normalization.py` & `matching.py`: Indian grocery synonym dictionary, food-safety/dietary filters, and negative equivalence guards across the live 180-SKU catalogue.
   - `units.py` & `budget.py`: `Decimal`-exact unit conversion with cross-family density guard, pack ceiling calculation, and checkout-aligned (`₹40` delivery `< ₹500`) budget optimizer.
   - `mba_bridge.py`: Invokes Phase 6 `enhanced_mba_service` (`include_admin_breakdown=False`) strictly for optional `"Smart Basket Additions"`.
   - `proposals.py` & `conversation.py`: Session-isolated multi-turn refinement state and live stale-proposal detection.
