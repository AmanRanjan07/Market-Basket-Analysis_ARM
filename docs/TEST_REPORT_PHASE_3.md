# BasketIQ — Phase 3 Verification & Test Report

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**University / Dept / Batch:** KL University, CSE-1, Batch 95 (`DSCI-07`)  
**Phase Status:** Phase 3 Code, Pipeline, Catalogue, and Isolated Test-Profile Runtime Verified  

---

## 1. Executed Test & Build Matrix

| Layer | Command Executed | Result | Scope & Notes |
| --- | --- | --- | --- |
| **Catalogue & Assets** | `python scripts/build_catalogue_and_assets.py` | **PASSED** (Exit 0) | Generated `basketiq_catalogue_v1.json` (10 categories, 180 SKUs `BIQ-001`..`BIQ-180`), `190` SVGs + placeholder, `product_asset_manifest.json` |
| **Data Pipeline CLI** | `ai-service/.venv/Scripts/python.exe scripts/run_phase3_pipeline.py` | **PASSED** (Exit 0) | Cleanly processed Dataset A (`300` baskets, `2,068` items) & Dataset C (`10,000` raw -> `9,525` clean baskets, `48,003` clean items, `475` excluded, `7,620`/`1,905` split) |
| **Python Unit & API Suite** | `ai-service/.venv/Scripts/python.exe -m pytest -v` | **21 PASSED, 0 FAILED** (`8.18s`) | Covers `test_security_and_api.py` (13 tests) + `test_phase3_pipeline.py` (8 tests: schema, duplicates, invalid quarantine, cancellation exclusion, identity namespaces, temporal splits, live bridge sanitization) |
| **Backend Spring Boot Suite** | `mvn -f backend/pom.xml test` | **43 PASSED, 0 FAILED, 0 ERRORS** (`41.292s`) | Covers Flyway `V1->V3` H2 migration test, `CatalogueSeederService` dry-run/idempotency, `/api/internal/analytics/*` zero-PII & token guard (`Phase3CatalogueAndBridgeTest`, 4 tests) + 39 Phase 1/2 tests |
| **Frontend Production Build** | `npm --prefix frontend run build` | **PASSED** (`11.08s`) | `1589 modules transformed`; `dist/index.html` `1.51 kB`, CSS `37.16 kB`, JS `357.03 kB`; bundle secret scan returned `0` hits |

---

## 2. Live Browser Smoke Test (`http://127.0.0.1:5173`, Isolated H2 Test Profile + FastAPI)

Temporary local daemons (`uvicorn` `:8000`, Spring Boot `test` profile `--app.catalogue.seed-on-startup=true` `:8081` seeding 180 SKUs/mappings, Vite `:5173`) were booted strictly for automated browser verification and stopped cleanly afterwards (`PORTS_FREE` verified on `5173, 8081, 8000`).

### Verified Checks Across `1366x768` and `1920x1080`

- **Console & API Errors:** `0` browser console errors and `0` HTTP `4xx`/`5xx` responses across all tested routes.
- **Branding & Currency (`1366x768` & `1920x1080`):** Title `"BasketIQ — Smarter Baskets. Better Decisions."`, visible BasketIQ branding with zero `"SmartGrocery"` references, INR `₹` formatting throughout, `10` active supermarket aisles rendered on `/`, zero horizontal overflow (`scrollWidth <= innerWidth`; `1912 <= 1920` on Full HD). *(Note: an initial client-side navigation to `/catalogue` temporarily rendered a zero-width grid container in headless webview before reload, after which reload/navigations rendered cleanly.)*
- **Catalogue Pagination, Filters & Assets (`/catalogue`):**
  - Page 1 showed `"Showing 24 of 180 active retail SKUs across 10 supermarket aisles"` (`"Page 1 of 8"`).
  - Clicking `Next` loaded Page 2 (`24` new cards starting with `BIQ-025`).
  - Category filter `"Snacks & Packaged Foods"` showed `"Showing 24 of 25 active retail SKUs"` (`"Page 1 of 2"`).
  - Search `"Atta"` returned `5` matching Indian supermarket SKUs (`Whole Wheat Chakki Atta — 5 kg`, `Value Pack — 10 kg`, etc.).
  - Every rendered SVG (`BIQ-*.svg`) loaded cleanly (`complete === true && naturalWidth > 0`).
- **Product Detail (`/products/5`):** Verified `Whole Wheat Chakki Atta — 5 kg`, `₹249.00`, `Pack Size: 5 kg`, `/images/products/BIQ-005.svg` loaded cleanly, and zero fabricated MBA association percentages (`Related Catalogue Items` honestly labels same-category fallback pending Phase 4).
- **Protected Route & Auth + Cart Flow:** Visiting `/admin` logged out redirected to `/login`; registering `Smoke Tester` on `/register` returned `200`, authenticated the header nav, and adding `Premium Aged Basmati Rice — 1 kg` (`₹149.00`) updated the basket drawer (`₹149.00` subtotal + `₹40.00` delivery = `₹189.00` total).

---

## 3. Environment Note (Local MySQL `dev` Startup)

- **MySQL TCP Reachability:** `127.0.0.1:3306` is listening (`MySQL80` / `MYSQL94` services active).
- **Pending Owner Env Config for `dev` Profile:** `.env` and `backend/.env` are absent from the repository and `SPRING_DATASOURCE_PASSWORD`, `JWT_SECRET`, `INTERNAL_SERVICE_SECRET` are not set in shell environment, so `SecurityConfigurationValidator` correctly blocks unconfigured `dev` MySQL startup until owner credentials are supplied locally. All Spring Boot backend and browser runtime checks executed cleanly against the isolated `test` H2 MySQL-mode profile (`Flyway V1->V3` verified).
