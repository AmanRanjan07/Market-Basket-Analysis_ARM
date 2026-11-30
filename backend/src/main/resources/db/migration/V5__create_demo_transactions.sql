CREATE TABLE IF NOT EXISTS demo_transactions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    demo_number VARCHAR(64) NOT NULL UNIQUE,
    user_id BIGINT NOT NULL,
    demo_profile_key VARCHAR(32) NULL,
    idempotency_key VARCHAR(128) NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'DEMO_SIMULATED',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_demo_tx_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT uq_demo_user_idemp UNIQUE (user_id, idempotency_key)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS demo_transaction_items (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    demo_transaction_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    product_name_snapshot VARCHAR(255) NOT NULL,
    unit_price_snapshot DECIMAL(10, 2) NOT NULL,
    quantity INT NOT NULL,
    CONSTRAINT fk_demo_item_tx FOREIGN KEY (demo_transaction_id) REFERENCES demo_transactions(id) ON DELETE CASCADE,
    CONSTRAINT fk_demo_item_product FOREIGN KEY (product_id) REFERENCES products(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
