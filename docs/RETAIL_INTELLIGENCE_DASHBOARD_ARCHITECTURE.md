# BasketIQ — Retail Intelligence Dashboard Architecture (Phase 9)

## 1. End-to-End Architecture

```
React 19 Storefront & Admin Console (/admin -> AdminDashboardPage.jsx)
  ├── Research Tabs (Overview, Data & Split, Association Mining, Customer RFM, Temporal Heatmap, BVS Lab, Evaluation, Assistant Telemetry)
  ├── Storefront Operations Tabs (Catalogue & Stock CRUD, Orders Fulfillment)
  └── Projector Presentation Mode Modal (15 slides, keyboard navigation)
         │  HTTPS / JWT (Authorization: Bearer <token>, ROLE_ADMIN enforced)
         ▼
Spring Boot 3.3.5 Security Gateway (port 8081)
  ├── SecurityConfig.java (.requestMatchers("/api/admin/**").hasRole("ADMIN"))
  ├── AdminAnalyticsController.java (@RequestMapping("/api/admin/analytics"))
  └── AiServiceProxy.java (injects X-Internal-Secret server-side)
         │  Private Local RPC + HMAC Secret Header
         ▼
Python FastAPI Analytics Engine (port 8000)
  ├── research_eval/service.py (ResearchDashboardService, read-only LRU artifact cache)
  ├── enhanced_mba/service.py (live BVS simulation sandbox — zero artifact mutation)
  └── data/artifacts/phase{4,5,6,9}/ & data/processed/
```

## 2. Non-Blocking Performance & Immutability Guarantees
- Loading dashboard pages **never** triggers full FP-Growth retraining or held-out test sweeps. All historical/statistical views read pre-computed cached JSON/CSV summaries in milliseconds.
- `POST /api/admin/analytics/bvs-lab/simulate` executes exclusively against in-memory training bundles and displays an explicit sandbox banner confirming zero mutation of frozen validation (`Phase 6`) or held-out (`Phase 9`) artifacts.
