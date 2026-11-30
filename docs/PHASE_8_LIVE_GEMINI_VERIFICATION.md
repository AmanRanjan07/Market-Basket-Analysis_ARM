# BasketIQ Phase 8.1 — Controlled Live Gemini Verification (`docs/PHASE_8_LIVE_GEMINI_VERIFICATION.md`)

**Date:** 2026-11-26  
**Scope:** Authorized maximum-3-request live smoke verification using local `ai-service/.env` credentials (`GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash-lite`) against isolated H2 `test` backend (`:8081`, 180 seeded SKUs), FastAPI (`:8000`, `ASSISTANT_PROVIDER_MODE=gemini`, `ASSISTANT_MAX_RETRIES=0`), and Vite (`:5173`).

---

## 1. Configuration & Provider Verification
- **SDK:** `langchain-google-genai` (`ChatGoogleGenerativeAI`).
- **Configured Model Identifier:** `gemini-2.5-flash-lite` (preserved from environment config).
- **API Key Status:** Present (`53` chars, read solely via server-side environment; never printed or exposed).
- **Hard Controls Applied:** `timeout=10.0s`, `max_retries=0` (`ASSISTANT_MAX_RETRIES=0`) so each test triggered **at most 1 HTTP request** to Google Gemini (**3 live requests total across the session**).

---

## 2. Live Smoke Execution Outcomes (3 Requests Executed Total)

### Test A — Meal-to-Cart (`"I want to prepare Dal Tadka for four people. I already have salt and cooking oil."`) — **Call #1 of 3**
- **Observed Outcome:** Real Gemini call executed (`3372.2 ms`), returned non-fenced/prose-wrapped response yielding `JSONDecodeError` before `response_mime_type="application/json"` was enabled -> **graceful fallback activated** cleanly (`providerMode="offline"`, `isFallback=true`, UI badge `"Offline Fallback"`, warning banner `"Provider fallback after JSONDecodeError"`).
- **Catalogue & Grounding Outcome:** Correctly identified `MEAL_TO_CART_SINGLE`, `Dal Tadka`, matched `6/7` active items (`₹774.00` subtotal, `₹0.00` free delivery eligible) and excluded `Iodized Salt` as pantry staple (`₹0.00`); `cooking oil` skipped cleanly because `Dal Tadka` used `Pure Bilona Desi Cow Ghee`. Separated 3 Optional Smart Basket Additions (`Royal Garam Masala Powder — 100 g` ₹82.00, `BVS 0.57`, `Confidence 28%`, `Lift 4.76x`).
- **Defects Identified & Corrected Post-Test A:**
  1. Added native `response_mime_type="application/json"`, `max_output_tokens=1400`, balanced `{...}` / list content block coercion in `_extract_json_block()`.
  2. Added English word-number servings parsing (`"four" -> 4`) in `_extract_servings()`.

### Test B — Budget Shopping (`"Build a vegetarian breakfast shopping basket under ₹500, including delivery charges."`) — **Call #2 of 3**
- **Observed Outcome:** With `response_mime_type="application/json"` active, Gemini API responded in **`2646.93 ms`** with syntactically valid JSON, triggering `ValueError` in `StructuredLlmPlan` because nullable defaulted fields (e.g., `servings: null` / `dishes: null`) were rejected before coercion -> **graceful fallback activated** cleanly (`providerMode="offline"`, `isFallback=true`, UI badge `"Offline Fallback"`).
- **Catalogue & Budget Outcome:** Classified `DIETARY_PREFERENCE_PLANNING`, grounded `3/4` matched items (`₹225.00` items + `₹40.00` delivery = `₹265.00`, `WITHIN_BUDGET`, `53% used`) and honestly marked ungrounded generic phrase `"Build A Vegetarian Breakfast..."` as `UNMATCHED` (`₹0.00`, never fabricated).
- **Defects Identified & Corrected Post-Test B:**
  1. Updated `validate_structured_llm_output()` in `security.py` to strip `None` values for defaulted optional fields while keeping strict type/enum validation and adversarial price/SKU rejection.
  2. Added `"vegetarian breakfast"` alias fallback in `recipes.py` and ensured LLM `ingredients` take precedence for unseen custom meal names.

### Test C — Smart Shopping Assistance (`"Compare available Basmati rice and Sona Masoori rice products and suggest suitable complementary grocery products."`) — **Call #3 of 3**
- **Observed Outcome (Live Gemini End-to-End Success):**
  - `providerMode`: **`"gemini"`** (Header badge `"Gemini Assisted"`, **zero fallback!**)
  - `providerModel`: **`"gemini-2.5-flash-lite"`**
  - `isFallback`: **`false`**
  - `latencyMs`: **`2582.1 ms`**
  - `intent`: **`PRODUCT_COMPARISON`**
- **Catalogue Comparison & Enhanced MBA Outcome:**
  - Side-by-side table rendered all 3 real rice SKUs: `BIQ-001` (`Premium Aged Basmati Rice — 1 kg`, `₹149.00`, `140` in stock), `BIQ-002` (`Royal Basmati Rice Family Pack — 5 kg`, `₹699.00`, `75` in stock), `BIQ-003` (`Daily Sona Masoori Rice — 5 kg`, `₹315.00`, `110` in stock).
  - Genuine **Enhanced MBA** complementary additions returned separately (`Royal Garam Masala Powder — 100 g` `₹82.00`, `BVS 0.57`, `Confidence 28%`, `Lift 4.76x`; `Roasted Coriander Dhaniya Powder` `₹65.00`; `Kashmiri Lal Mirch Chilli Powder` `₹115.00`) with working `"Why this?"` explanation panel and zero confidential profitability breakdowns.

---

## 3. Local Projector Screenshots (`docs/verification/phase8-live/`)
- `01-assistant-welcome-1366x768.png` (`1366x768`, `Gemini Assisted` welcome state)
- `02-test-a-dal-tadka-review-1366x768.png` (`1366x768`, Dal Tadka excluded salt, `"Why this?"` expanded, `"Confirm Adding 6 Verified Items ₹774.00"`)
- `03-test-b-veg-breakfast-budget-1366x768.png` (`1366x768`, Vegetarian budget breakdown with `₹225 + ₹40 delivery = ₹265`, `Within Budget`)
- `04-test-c-comparison-mba-1920x1080.png` (`1920x1080`, Live `Gemini Assisted` side-by-side Basmati & Sona Masoori comparison + Enhanced MBA)
