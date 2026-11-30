# BasketIQ Phase 8 — AI Assistant Baseline Audit (`docs/AI_ASSISTANT_AUDIT.md`)

**Date:** 2026-11-26  
**Scope:** Baseline audit of legacy `ai-service/assistant.py`, `ai-service/main.py`, `backend/.../AiController.java`, `backend/.../AiServiceProxy.java`, `backend/.../InternalCatalogueController.java`, `backend/.../ProductService.java`, and `frontend/src/components/AiAssistantDrawer.jsx` prior to Phase 8 overhaul.

---

## 1. Current Architecture & Installed LLM SDK

- **Python SDK (`ai-service/requirements.txt`):** `langchain>=0.2.0`, `langchain-core>=0.2.0`, `langchain-google-genai>=2.0.0`.
- **Provider Configuration (`ai-service/assistant.py`, `ai-service/.env.example`):**
  - Instantiates `ChatGoogleGenerativeAI` from `langchain_google_genai` using `GEMINI_API_KEY` and `GEMINI_MODEL` (default `"gemini-2.5-flash-lite"`, `temperature=0.3`, `max_output_tokens=600`, `request_timeout=10.0`).
  - Existing configured credentials and model environment variable are preserved without modification.
- **Public & Internal Endpoints:**
  - Frontend -> Spring Boot (`/api/ai/chat`, `/api/ai/meal-to-cart/plan` `[permitAll]`; `/api/ai/meal-to-cart/confirm-add` `[USER, ADMIN]`).
  - Spring Boot -> Python FastAPI (`POST /chat`, `POST /meal-to-cart/plan` guarded by `X-Internal-Secret`).
  - Python FastAPI -> Spring Boot (`GET /api/internal/products/search`, guarded by `X-Internal-Secret`).

---

## 2. Verified Gaps & Deficiencies in Legacy Assistant

### 2.1 Substring Catalogue Matching & False Positives
- `assistant.py` queries `/api/internal/products/search?q=<term>&limit=2`, which runs Spring JPA `LIKE LOWER(CONCAT('%', :search, '%'))` across `name`, `description`, and `brand`.
- In the 180-SKU `basketiq_catalogue_v1.json` catalog, raw substring queries trigger severe semantic mismatches:
  - `"salt"` matches snack items (`Classic Salted Potato Chips — BIQ-026`, `Baked Multigrain Sea Salt Chips — BIQ-029`, `Roasted Salted Crunchy Peanuts — BIQ-044`) or dairy (`Classic Salted Table Butter — BIQ-054`) unless constrained to `subcategory == "Salts"` (`BIQ-020`, `BIQ-021`).
  - `"oil"` matches non-food personal care (`Pure Cold-Pressed Coconut Hair Oil — BIQ-151`, `NON_FOOD`) or snacks (`Kerala Coconut Oil Banana Chips — BIQ-028`) unless restricted to edible cooking oils (`cooking-oils-spices` / `Oils`).
  - `"garlic"` matches `Spicy Red Chilli Garlic Sauce — BIQ-110` even when a recipe calls for fresh garlic cloves (not present in `fresh-produce`).
  - `"milk"` risks matching flavoured sweetened milk drinks (`BIQ-068`, `BIQ-069`) instead of plain cooking milk (`BIQ-051..053`).
  - `"butter"` risks matching `Peanut Butter` (`BIQ-171..172`) or `Butter Cookies` (`BIQ-036`) unless scoped to `dairy-breakfast` / `Butter`.
- `ProductService.searchProducts` only checks `active = true` and does **not** filter `stockQuantity > 0` or rank exact/category compatibility.

### 2.2 Recipe Planning, Pack Sizing & Unit Math Bugs
- `RECIPES_DB` contains only 3 fixed dishes (`paneer butter masala`, `dal tadka`, `vegetable biryani`). Any other dish uses a crude fallback `[dish first word, onion, tomato, oil, garlic]`.
- `pack_qty` ignores package weights/volumes completely (`1 if servings <= 3 else 2`), e.g., proposing 2× 5kg rice packs or 1× 100g spice regardless of recipe quantity `750g` or `1.2L`.
- Zero unit normalization (`g <-> kg`, `ml <-> L`), zero density guard preventing silent mass-to-volume conversion, zero multi-meal ingredient aggregation before ceiling pack calculation, and no pantry-staple exclusion logic.

### 2.3 Budget & Checkout Alignment Gaps
- `plan_meal_ingredients` warns on `purchasable_total > budget` only, even though `OrderService.java` applies `₹40.00` delivery fee when `0 < subtotal < ₹500.00`. Thus a `₹480` basket under a `₹500` strict target passes `budgetWarning=False` despite costing `₹520` total at checkout.
- No deterministic budget optimization (e.g., pack size downsizing, optional-item pruning, cheaper eligible category substitute) exists.

### 2.4 Security, Privacy & Redaction Gaps
- `ProductService.mapToDto()` populates `costPrice` and `costPriceSource` into `ProductDto`. While `RecommendationController.sanitizePublicProduct()` explicitly sets both to `null`, `InternalCatalogueController` (`/api/internal/products/search`, `/batch`, `/{id}`) and `ProductController` (`/api/products`) currently serialize `costPrice` when non-null — risking exposure of confidential cost/margin metadata to the assistant context and storefront responses.
- No system-level prompt-injection sanitizer, output schema validator, or explicit allowlisted tool registry exists in `assistant.py`.
- Direct cart addition inside legacy chat (`addToCart(p.id, 1)`) exists without structured proposal revalidation or stale-price/stock detection prior to cart mutation.
- Zero session state management for multi-turn revisions (`servings`, `budget`, pantry exclusions, dietary filters, proposal history).

### 2.5 Missing Phase 6 Enhanced MBA & Accessibility Integration
- Legacy assistant makes zero calls to Phase 6 `enhanced_mba_service`; suggested items in chat rely purely on literal keyword searches.
- `AiAssistantDrawer.jsx` (confirmed in Phase 7 accessibility review) lacks `role="dialog"`, `aria-modal="true"`, Escape-key handling, body scroll lock, focus restoration, provider-mode indicator, and structured explanation badges (`Why this?`).

---

## 3. Remediation Plan (Phase 8 Target)
1. Implement `ai-service/assistant_engine/` with strict Pydantic schemas, Indian grocery synonym & non-equivalence normalization, unit/pack engine, catalogue-grounded matcher, budget optimizer, safe substitutions, allowlisted tool layer, `GeminiProviderAdapter` + `MockGeminiProvider`, and `enhanced_mba_service` bridge.
2. Strictly redact `costPrice` / `costPriceSource` from public and AI-facing internal product endpoints (`ProductController`, `InternalCatalogueController`), add bounded `/assistant/*` FastAPI + Spring Boot endpoints with server-derived identity and cart revalidation/confirmation.
3. Overhaul `AiAssistantDrawer.jsx` cleanly within existing BasketIQ Phase 7 design tokens with full dialog accessibility, multi-turn conversation, structured meal/comparison/budget/MBA cards, and explicit confirmation flow.
