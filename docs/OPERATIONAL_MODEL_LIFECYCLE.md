# BasketIQ — Operational Model Refresh & Versioning Lifecycle (Phase 12)

**Status:** `IMPLEMENTED AND UNIT-TESTED` (`OperationalModelManager` + `AdminController` + `AdminDashboardPage.jsx`)

---

## 1. Isolation Guarantee

All operational model artifacts are written exclusively to:
- `data/artifacts/operational/registry.json`
- `data/artifacts/operational/versions/<versionId>/` (`fp_growth_rules.json`, `eclat_rules.json`, `customer_profiles.json`, `manifest.json`)

Frozen Phase 9 / 9.1 academic research artifacts (`data/artifacts/phase4..phase9_uci/`, `data/processed/`, `data/external/`) are **never** modified.

---

## 2. Lifecycle Stages

1. **Ingestion (`fetch_live_orders_from_backend` + `ingest_and_clean_orders`):**
   - Calls `GET /api/internal/analytics/orders` (`X-Internal-Secret`).
   - Deduplicates by `canonicalTransactionId`, excludes `CANCELLED` / `PAYMENT_FAILED` / `PENDING_PAYMENT` / `REFUNDED` / `RETURNED`, validates `BIQ-*` SKUs with `quantity > 0`, and derives `Asia/Kolkata` period contexts.
   - Records `sourceProvenance = "LIVE_APPLICATION_ORDERS"`.
2. **Minimum Volume Guard:**
   - If eligible orders `< min_transactions` (`20` in production, configurable in tests), returns `INSUFFICIENT_VOLUME` without fabricating rules or segments, preserving the last-known-good operational model or frozen research fallback.
3. **Mining & Atomic Activation:**
   - Runs both `mine_frequent_itemsets_fpgrowth` and `mine_frequent_itemsets_eclat` + `generate_association_rules`, validates parity (`len(fp_rules) == len(ec_rules)`), computes SHA-256 hashes, and atomically updates `registry.json` (`activeVersion`, `previousVersion`) under a `threading.Lock()` (blocking concurrent refreshes).
4. **Admin Endpoints & Rollback:**
   - `GET /api/admin/models/status` (`ROLE_ADMIN`)
   - `POST /api/admin/models/refresh` (`ROLE_ADMIN`)
   - `POST /api/admin/models/rollback` (`ROLE_ADMIN`)
   - Exposed in `AdminDashboardPage.jsx` (`Products` / operational management tab).
