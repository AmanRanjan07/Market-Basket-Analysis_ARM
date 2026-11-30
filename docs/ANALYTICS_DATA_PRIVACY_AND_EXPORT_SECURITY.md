# BasketIQ — Analytics Privacy, RBAC & Export Security Policy

## 1. Zero-Trust Access Controls
- Unauthenticated requests and authenticated `ROLE_USER` tokens are deterministically rejected (`401`/`403`) on `/api/admin/analytics/**` via `SecurityConfig.java` and `@PreAuthorize("hasRole('ADMIN')")` on [AdminAnalyticsController.java](../backend/src/main/java/com/smartgrocery/admin/AdminAnalyticsController.java) (verified in `Phase9AnalyticsIntegrationTest.java`).
- Direct requests to FastAPI `/analytics/**` without a matching `X-Internal-Secret` fail closed with HTTP `401` or `503` (verified in `test_phase9_research.py`).
- Customer storefront recommendation and Gemini assistant endpoints continue redacting synthetic wholesale margins (`costPrice`) and admin profit breakdowns.

## 2. PII Elimination & Path Allowlisting
- Neither customer scatter projections, cluster assignments, segment tables, nor CSV exports contain names, emails, addresses, phone numbers, or database primary customer IDs (`pseudonymous` segment aggregates only).
- Both Spring Boot and FastAPI enforce strict allowlists for `datasetId` (`basketiq_synthetic`, `legacy_instacart`), `algorithm` (`fp_growth`, `eclat`), and export `type` — blocking directory traversal (`400 Bad Request`).

## 3. Spreadsheet Formula Injection Neutralization
All CSV cells serialized via [service.py](../ai-service/research_eval/service.py) `sanitize_csv_cell()` inspect leading characters in `('=', '+', '-', '@', '\t', '\r')` and prefix `'`, preventing DDE/formula execution in Excel/LibreOffice (verified in `test_csv_formula_injection_neutralized`).
