# BasketIQ Phase 8 — Observability Metrics (`docs/ASSISTANT_OBSERVABILITY_METRICS.md`)

**Module:** `ai-service/assistant_engine/observability.py`  
**Endpoint:** `GET /api/ai/assistant/metrics` (strictly `ROLE_ADMIN` in Spring Boot; `X-Internal-Secret` in FastAPI)

Tracked metrics (`AssistantMetricsRecorder`):
- `totalRequests`: Count of handled assistant requests.
- `safetyBlockedCount`: Requests rejected by prompt-injection / exfiltration checks.
- `fallbackCount`: Requests degraded safely after provider error/timeout/invalid schema.
- `averageLatencyMs`: Rolling mean end-to-end orchestration latency in milliseconds.
- `intentDistribution`: Counter breakdown across `AssistantIntent` values.
- `providerDistribution`: Counter breakdown across `gemini`, `mock`, and `offline`.
- `toolCallCounts`: Invocation counts per allowlisted tool (`fetch_catalogue_snapshot`, `search_products`, `get_mba_recommendations`).
- `ingredientGrounding`: Aggregate matched vs unmatched ingredient counts.

Zero raw prompts, user emails, customer IDs, or API secrets are persisted or exposed in observability payloads.
