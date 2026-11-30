# BasketIQ Phase 8 — Fallback & Provider Resilience (`docs/ASSISTANT_FALLBACK_AND_RESILIENCE.md`)

**Module:** `ai-service/assistant_engine/providers.py`, `backend/.../AiServiceProxy.java`

1. **Three Provider Modes:**
   - `gemini`: Uses `ChatGoogleGenerativeAI` from `langchain_google_genai` with `GEMINI_MODEL` env variable (default `"gemini-2.5-flash-lite"`) and `request_timeout = 10.0s`, preserving existing configured credentials untouched.
   - `mock`: Uses deterministic `MockGeminiProvider` for reproducible automated tests, browser E2E runs, and simulated failure scenarios (`timeout`, `quota_429`, `malformed_json`, `hallucinated_price_and_sku`).
   - `offline`: Uses `build_deterministic_plan()` with Indian dish decomposition, synonym resolution, dietary parsing, and budget extraction—guaranteeing reliable demo functionality even with zero network/API quota.
2. **Automatic Graceful Degradation:** If Gemini/LangChain raises a timeout, rate-limit, network exception, or invalid JSON on retry, `ProviderOrchestrator` falls back cleanly to `offline` with `isFallback=True`, non-sensitive `fallbackReason`, and transparent UI badge (`Offline Fallback`).
3. **Spring Boot Proxy Safety:** `AiServiceProxy.forwardAssistantPost()` returns a structured sanitized JSON fallback if FastAPI is unreachable, never exposing internal URLs, stack traces, or secrets.
