# BasketIQ — Phase 9 Analytics & Export API Documentation

All endpoints under `/api/admin/analytics/**` are strictly protected by Spring Security (`hasRole('ADMIN')`) and authenticated server-to-server via `X-Internal-Secret` to Python FastAPI (`/analytics/**`).

| Spring Boot Route | Upstream FastAPI Route | Purpose |
|---|---|---|
| `GET /api/admin/analytics/overview?datasetId=...` | `GET /analytics/overview` | Executive KPIs, provenance disclosure, held-out snapshot metrics, ECLAT speedup. |
| `GET /api/admin/analytics/data-quality?datasetId=...` | `GET /analytics/data-quality` | 7-stage cleaning funnel, exclusions, basket size stats & histogram, SHA-256 split hash. |
| `GET /api/admin/analytics/rules` | `GET /analytics/rules` | Paginated filterable rule explorer (`algorithm`, `search`, `category`, `minSupport`, `minConfidence`, `minLift`, `sortBy`). |
| `GET /api/admin/analytics/network` | `GET /analytics/network` | Bounded SVG network graph JSON with explicit `rule_conjunction` hyperedge nodes. |
| `GET /api/admin/analytics/itemsets` | `GET /analytics/itemsets` | Enriched frequent itemsets by length, FP-Growth/ECLAT runtime parity, 5×4 threshold sweep. |
| `GET /api/admin/analytics/customers` | `GET /analytics/customers` | Anonymized RFM segments, histograms, K-Means `k=2..8` validation, 240-point scatter sample. |
| `GET /api/admin/analytics/temporal` | `GET /analytics/temporal` | `7×24` training order density matrix, shopping periods, monthly trend, context rule lifts. |
| `POST /api/admin/analytics/bvs-lab/simulate` | `POST /analytics/bvs-lab/simulate` | Live non-mutating custom-weight BVS simulation returning rank shifts + 6-component breakdowns. |
| `GET /api/admin/analytics/research-evaluation` | `GET /analytics/research-evaluation` | Frozen protocol, leakage audit, Phase 6 val, Phase 9 test, bootstrap CIs, ablation, Pareto frontier. |
| `GET /api/admin/analytics/assistant-evaluation` | `GET /analytics/assistant-evaluation` | Offline guardrail compliance (`1.0`), Phase 8.1 3-request Gemini log, runtime counters. |
| `GET /api/admin/analytics/export?type=...&datasetId=...` | `GET /analytics/export` | Authenticated attachment export (`rules_csv`, `itemsets_csv`, `research_metrics_csv`, `customer_segments_csv`, `temporal_csv`, `bvs_comparison_csv`, `research_summary_json`). |
