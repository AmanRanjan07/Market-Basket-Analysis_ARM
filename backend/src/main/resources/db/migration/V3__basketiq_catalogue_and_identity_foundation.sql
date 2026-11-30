-- BasketIQ Phase 3 Additive Migration V3
-- Preserves all V1/V2 tables, historical product IDs (1..30), categories (1..8), orders, and reviews.

-- 1. Extend categories with slug, display_order, and active flag (MySQL 8 & H2 MySQL-mode compatible)
ALTER TABLE categories ADD COLUMN slug VARCHAR(120) NULL;
ALTER TABLE categories ADD COLUMN display_order INT NOT NULL DEFAULT 100;
ALTER TABLE categories ADD COLUMN active BOOLEAN NOT NULL DEFAULT TRUE;

CREATE UNIQUE INDEX uk_category_slug ON categories(slug);

-- Keep category id=1 (Fresh Produce) as supporting category #10;
-- Retire legacy overlapping sub-categories (2..8) from active navigation while preserving FK integrity for legacy products (1..30).
UPDATE categories SET slug = 'fresh-produce', display_order = 10, active = TRUE,
    description = 'Supporting fresh produce selection (apples, bananas, tomatoes, potatoes, onions)'
WHERE id = 1;

UPDATE categories SET active = FALSE, display_order = 99 WHERE id BETWEEN 2 AND 8;

-- 2. Extend products with SKU, slug, subcategory, package metadata, nullable cost_price, provenance, and dietary tags
ALTER TABLE products ADD COLUMN sku VARCHAR(64) NULL;
ALTER TABLE products ADD COLUMN slug VARCHAR(180) NULL;
ALTER TABLE products ADD COLUMN subcategory VARCHAR(100) NULL;
ALTER TABLE products ADD COLUMN package_qty DECIMAL(10, 2) NULL;
ALTER TABLE products ADD COLUMN package_unit VARCHAR(30) NULL;
ALTER TABLE products ADD COLUMN cost_price DECIMAL(10, 2) NULL;
ALTER TABLE products ADD COLUMN cost_price_source VARCHAR(30) NULL;
ALTER TABLE products ADD COLUMN provenance VARCHAR(40) NOT NULL DEFAULT 'LEGACY_SEED';
ALTER TABLE products ADD COLUMN dietary_tags VARCHAR(200) NULL;

CREATE UNIQUE INDEX uk_product_sku ON products(sku);
CREATE INDEX idx_product_category_active ON products(category_id, active);
CREATE INDEX idx_product_provenance ON products(provenance);

-- Preserve legacy products 1..30 intact for historical order/review integrity,
-- tag provenance and hide from active supermarket browsing so fresh vegetables do not dominate BasketIQ.
UPDATE products
SET sku = CONCAT('LEG-', LPAD(id, 3, '0')),
    provenance = 'LEGACY_SEED',
    cost_price = NULL,
    cost_price_source = 'UNAVAILABLE',
    active = FALSE
WHERE id BETWEEN 1 AND 30 AND sku IS NULL;

-- 3. Explicit external product identity mapping table (prevents ID collisions across datasets)
CREATE TABLE IF NOT EXISTS product_external_mapping (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    source_dataset VARCHAR(64) NOT NULL,
    external_product_id VARCHAR(100) NOT NULL,
    external_product_name VARCHAR(255) NOT NULL,
    canonical_product_id VARCHAR(120) NOT NULL,
    product_id BIGINT NULL,
    mapping_method VARCHAR(50) NOT NULL,
    confidence DECIMAL(5, 4) NOT NULL DEFAULT 0.0000,
    verified BOOLEAN NOT NULL DEFAULT FALSE,
    provenance VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uk_source_ext_product UNIQUE (source_dataset, external_product_id),
    CONSTRAINT fk_extmap_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL
);

CREATE INDEX idx_extmap_canonical ON product_external_mapping(canonical_product_id);
