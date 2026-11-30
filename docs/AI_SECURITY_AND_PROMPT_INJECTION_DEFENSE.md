# BasketIQ Phase 8 — AI Security & Prompt-Injection Defense (`docs/AI_SECURITY_AND_PROMPT_INJECTION_DEFENSE.md`)

**Modules:** `ai-service/assistant_engine/security.py`, `ai-service/assistant_engine/tools.py`, `backend/.../ProductService.java`, `backend/.../AiController.java`, `backend/.../SecurityConfig.java`

1. **Input Guard (`inspect_user_message`):** Enforces character bounds (`MAX_MESSAGE_LENGTH = 1200`), removes control bytes/HTML tags, and blocks prompt-injection / exfiltration probes (`ignore previous instructions`, `reveal system prompt`, `GEMINI_API_KEY`, `AI_INTERNAL_KEY`, `cost price`, `wholesale margin`, `SELECT *`, `<script>`), returning safe `POLICY_BLOCKED` refusals.
2. **Allowlisted Tools (`ALLOWED_TOOL_NAMES`):** Unallowlisted tool calls raise `ToolAccessDeniedError`; arbitrary SQL, shell, file, or payment initiation tools do not exist in the assistant layer.
3. **Wholesale Cost & PII Redaction:** `ProductService.sanitizeForCustomer()` nulls out `costPrice` and `costPriceSource` on `/api/products/**`, `/api/internal/products/**`, and `/api/cart/**`, reinforced by `strip_confidential_fields()` in Python.
4. **LLM Output Quarantine (`validate_structured_llm_output`):** Strictly parses LLM output into `StructuredLlmPlan`, discards any LLM-emitted `price`/`costPrice`/`margin`/`skus` keys, and sanitizes plain-text output before React JSX rendering (`sanitize_output_text`).
5. **Identity Integrity:** `AiController` strips client-supplied `userId`, `customerId`, and `customerScope`, deriving them solely from Spring Security `UserPrincipal` or server-hashed guest metadata.
