# Dataset Provenance Registry

BasketIQ strictly isolates four dataset tiers so synthetic, legacy, public research, and live application transactions never mix silently.

| Dataset Tier | Identifier (`source_dataset`) | Location | Synthetic? | Provenance & Characteristics |
|---|---|---|---|---|
| **Dataset A (Legacy Demo)** | `instacart_legacy` | `ai-service/dataset/{orders.csv, order_products__prior.csv, products.csv}` | **Yes** | Original 300-order, 75-user, 30-product Instacart-format synthetic file set preserved byte-for-byte (`orders.csv` SHA-256 `607fc18f318e...`). No calendar dates, cancellation status, or prices. |
| **Dataset B (Public Research)** | `instacart_research` / `uci_online_retail` | `data/research/` *(optional user-supplied)* | **No (Public Research)** | Ingestion interface implemented in [preprocessing.py](file:///c:/Users/91799/Desktop/mba1/ai-service/pipeline/preprocessing.py) & [download_kaggle_dataset.py](file:///c:/Users/91799/Desktop/mba1/scripts/download_kaggle_dataset.py). Not bundled/downloaded automatically without user approval. |
| **Dataset C (BasketIQ Synthetic)** | `basketiq_synthetic` | `data/processed/basketiq_synthetic/` | **Yes (`is_synthetic=True`)** | Reproducible 10,000-transaction, 1,000-requested-customer (976 active), 180-SKU Indian supermarket benchmark (`seed=42`, 12 months `Asia/Kolkata`, includes `COMPLETED`, `CANCELLED`, `PAYMENT_FAILED`). |
| **Dataset D (Live Application)** | `basketiq_live_app` | MySQL `smart_grocery` via `/api/internal/analytics/orders` | **No (Live App)** | Real customer orders created inside BasketIQ, exported pseudonymously (`app_user:<id>`) with `created_at`, `order_status`, and `order_items` snapshots. |
