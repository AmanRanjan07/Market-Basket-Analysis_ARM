# Database Migration Report (Flyway `V3`)

**Migration File:** [V3__basketiq_catalogue_and_identity_foundation.sql](file:///c:/Users/91799/Desktop/mba1/backend/src/main/resources/db/migration/V3__basketiq_catalogue_and_identity_foundation.sql)  
**Predecessors:** `V1__init_schema.sql`, `V2__seed_initial_data.sql` (unmodified)  
**Compatibility:** Tested against isolated H2 (`MODE=MySQL`) and written using MySQL 8.x compatible DDL statements.

---

## Additive Schema Changes

1. **`categories` Table:**
   - Added `slug VARCHAR(120) NULL` (`uk_category_slug`), `display_order INT NOT NULL DEFAULT 100`, `active BOOLEAN NOT NULL DEFAULT TRUE`.
   - Updated `id = 1` (`Fresh Produce`) to `slug = 'fresh-produce'`, `display_order = 10`, `active = TRUE`.
   - Set `active = FALSE`, `display_order = 99` on legacy overlapping categories `2..8` while retaining all rows and foreign keys.

2. **`products` Table:**
   - Added `sku VARCHAR(64) NULL` (`uk_product_sku`), `slug VARCHAR(180) NULL`, `subcategory VARCHAR(100) NULL`, `package_qty DECIMAL(10,2) NULL`, `package_unit VARCHAR(30) NULL`, `cost_price DECIMAL(10,2) NULL`, `cost_price_source VARCHAR(30) NULL`, `provenance VARCHAR(40) NOT NULL DEFAULT 'LEGACY_SEED'`, `dietary_tags VARCHAR(200) NULL`.
   - Added indexes `idx_product_category_active` and `idx_product_provenance`.
   - Marked existing `1..30` rows with `sku = 'LEG-001'..'LEG-030'`, `provenance = 'LEGACY_SEED'`, `cost_price = NULL`, `cost_price_source = 'UNAVAILABLE'`, `active = FALSE` without altering names, categories, prices, orders, or reviews.

3. **`product_external_mapping` Table (New):**
   - Columns: `id`, `source_dataset`, `external_product_id`, `external_product_name`, `canonical_product_id`, `product_id` (nullable FK -> `products(id)` `ON DELETE SET NULL`), `mapping_method`, `confidence`, `verified`, `provenance`, `created_at`.
   - Constraints: `uk_source_ext_product (source_dataset, external_product_id)` and `fk_extmap_product`.

---

## Verification & Rollback Strategy
- **Isolated Verification:** Executed `Flyway.migrate()` (`V1` -> `V2` -> `V3`) cleanly in [Phase3CatalogueAndBridgeTest.java](file:///c:/Users/91799/Desktop/mba1/backend/src/test/java/com/smartgrocery/Phase3CatalogueAndBridgeTest.java), verifying 30 preserved `LEGACY_SEED` products, intact `"Fresh Red Tomatoes (Tamatar)"` at `id=1`, and 3 intact `reviews`.
- **Live MySQL Safety:** Not yet applied to live MySQL `smart_grocery` schema because local DB credentials are stored externally by the owner; requires owner confirmation/backup before running `dev` startup.
- **Rollback Plan:** Because `V3` is strictly additive (`ADD COLUMN`, `CREATE TABLE`, reversible `active` flags), rollback involves restoring pre-migration `mysqldump` snapshot or dropping the additive table/columns in reverse order.
