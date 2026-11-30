# BasketIQ — Product Identity Mapping Strategy (Phase 3)

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**Implementation:** `ai-service/pipeline/identity_mapping.py` + Flyway `V3` (`product_external_mapping`)  

---

## 1. Core Design Principle: Zero Numeric ID Conflation

In the pre-Phase 3 baseline, legacy Instacart `product_id` values (`1..30`) happened to mirror `V2__seed_initial_data.sql` IDs (`1..30`), creating an implicit risk of colliding numeric IDs across datasets and live catalog additions.

Phase 3 eliminates implicit numeric ID assumptions by enforcing **explicit, source-namespaced canonical product identities**:

| Source Dataset | Canonical ID Namespace | Match Method | `basketiq_sku` Target |
| --- | --- | --- | --- |
| `basketiq_synthetic` (Dataset C) | `basketiq:<sku>` | `EXACT_SKU` (`confidence = 1.0`, `verified = true`) | `BIQ-001` .. `BIQ-180` |
| `basketiq_live_app` (Dataset D) | `basketiq:<sku>` | `EXACT_SKU` (`confidence = 1.0`, `verified = true`) | `BIQ-001` .. `BIQ-180` |
| `instacart_legacy` (Dataset A) | `legacy_instacart:<id>` | `VERIFIED_SEED_ALIGNMENT` (`confidence = 1.0`) | `None` (strictly isolated from `BIQ-*` SKUs; mapped to `LEG-001`..`LEG-030` in DB) |
| External research CSV (Dataset B) | `<source_dataset>:<ext_id>` | Unambiguous exact normalized name match (`EXACT_NORMALIZED_NAME`) or preserved unlinked source namespace | Linked only on unique 1-to-1 normalized name match; ambiguous multi-matches rejected |

---

## 2. Database & Pipeline Alignment

1. **Relational Table (`product_external_mapping` in Flyway `V3`):**
   - Stores `(source_dataset, external_product_id)` unique constraint, `external_product_name`, `canonical_product_id`, `product_id` FK (`ON DELETE SET NULL`), `mapping_method`, `confidence`, `verified`, `provenance`, and `created_at`.
   - `CatalogueSeederService.seedCatalogue(...)` records/updates verified `BASKETIQ_SEED_V1` identity mappings whenever products are seeded.
2. **Legacy Historical Preservation (`V3`):**
   - Original products `1..30` retain their historical primary keys (`id = 1..30`) for `order_items` / `reviews` foreign key integrity, are tagged `sku = 'LEG-001'..'LEG-030'`, `provenance = 'LEGACY_SEED'`, and `active = false` so they never leak into active `BIQ-*` supermarket SKUs.
3. **Python Identity Mapper (`build_product_identity_mappings`):**
   - Outputs `product_identity_mapping.csv` with empty-input-safe column headers and records any unmatched SKUs (`UNKNOWN_SKU`, `UNMAPPED_LEGACY_ID`) cleanly into `unmatched_products.csv` and `data_quality_report.json` (`unmatched_product_count`).

---

## 3. Verification Summary

- Verified in `ai-service/tests/test_phase3_pipeline.py` that Dataset C achieves `0` unmatched products across all `180` SKUs, Dataset A maps all `30` legacy products without colliding with `BIQ-*` SKUs, and `/api/internal/analytics/mappings` exposes verified DB mappings to the Python service.
