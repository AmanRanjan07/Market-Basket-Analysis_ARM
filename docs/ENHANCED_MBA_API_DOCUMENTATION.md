# Enhanced MBA API Documentation (Phase 6)

## 1. Python FastAPI AI Service Endpoints (`:8000`, `X-Internal-Secret` Required)
All endpoints return HTTP `401/403` when `X-Internal-Secret` is missing/invalid and HTTP `400` for invalid datasets or malformed custom weights (`sum != 1.0` or negative weight).

- `GET /enhanced-mba/metadata?datasetId={id}` — Schema `6.0.0` metadata, component availability matrix, and 5 Phase 5 demo customer archetypes.
- `GET /enhanced-mba/configurations` — Validated weight profiles (`balanced`, `relevance_oriented`, `business_oriented`, `discovery_oriented`), modes, and context options.
- `GET /enhanced-mba/validation-summary?datasetId={id}` — Internal sub-validation, ablation, and weight sensitivity artifacts.
- `GET /enhanced-mba/stability-summary?datasetId={id}&limit=50` — Rule stability rankings across chronological windows.
- `POST /enhanced-mba/recommend` — Core BVS ranking endpoint (`includeAdminBreakdown=False` redacts all profitability/cost values).
- `POST /enhanced-mba/compare` — Admin inspection endpoint returning Traditional MBA and Enhanced BVS rankings side-by-side with `adminBreakdown`.
- `POST /enhanced-mba/explain` — Candidate-level deterministic explanation & component reconciliation.

## 2. Java Spring Boot Gateway Endpoints (`:8081`)
### Public / Customer Storefront (`Cost & Margin Strictly Redacted`)
- `GET /api/recommendations/products/{id}?limit=4&mode=enhanced_mba&weightProfile=balanced` — Derives optional `customerId` strictly from JWT `@AuthenticationPrincipal` (`app_user:<id>`), ignoring spoofed query params, and nulls/omits `costPrice`/`costPriceSource`.
- `POST /api/recommendations/cart` — Cart basket cross-sell via Enhanced MBA with identical JWT derivation and cost isolation.
- `GET /api/recommendations/personalized` (`@PreAuthorize("hasAnyRole('USER','ADMIN')")`) — Returns 401/403 if anonymous; computes shopper-scoped cross-sells for `app_user:<id>`.

### Administrative (`@PreAuthorize("hasRole('ADMIN')")` Required -> `403` otherwise)
- `GET /api/admin/enhanced-mba/configurations`
- `GET /api/admin/enhanced-mba/metadata?datasetId=...`
- `GET /api/admin/enhanced-mba/validation-summary?datasetId=...`
- `GET /api/admin/enhanced-mba/stability-summary?datasetId=...&limit=50`
- `POST /api/admin/enhanced-mba/compare`
- `POST /api/admin/enhanced-mba/explain`
