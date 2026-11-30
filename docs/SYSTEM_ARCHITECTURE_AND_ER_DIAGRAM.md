# BasketIQ — System Architecture & Database ER Diagram

**KL University | CSE-1 | Batch 95 | Use Case DSCI-07**

---

## 1. System Architecture Diagram

```mermaid
flowchart LR
    User["Shopper / Faculty Browser\n(React 18 + Vite :5173)"]
    OfflineCache["Local Offline Snapshots\n(/offline_demo/*.json)"]
    Spring["Spring Boot Backend\n(Java 21 :8081)\nJWT Auth · RBAC · Cart · Orders"]
    DB[("H2 Test DB / MySQL 8.x Dev\n(Flyway V1–V3 · 14 Tables)")]
    FastAPI["FastAPI AI & Analytics Service\n(Python 3.11 :8000)\nFP-Growth · ECLAT · RFM · BVS"]
    Artifacts[("Frozen Research Artifacts\n(data/artifacts/phase9/)")]
    Assistant["Gemini / Mock Assistant\n(Server-Side Grounded Tooling)"]

    User -- "HTTPS / REST + JWT" --> Spring
    User -. "Offline Fallback (GET only,\n?offline=1 read-only)" .-> OfflineCache
    Spring -- "JPA / Hibernate" --> DB
    Spring -- "X-Internal-Secret\nREST Proxy" --> FastAPI
    FastAPI --> Artifacts
    FastAPI --> Assistant
```

---

## 2. Database Entity-Relationship Diagram (Flyway `V1`–`V3`)

```mermaid
erDiagram
    users ||--o{ oauth_accounts : "links"
    users ||--o| carts : "owns"
    users ||--o{ orders : "places"
    users ||--o{ reviews : "writes"
    users ||--o{ shopping_lists : "saves"

    categories ||--o{ products : "contains"
    products ||--o{ cart_items : "in_cart"
    products ||--o{ order_items : "purchased_in"
    products ||--o{ reviews : "reviewed_in"
    products ||--o{ shopping_list_items : "saved_in"
    products ||--o{ product_external_mapping : "mapped_to"

    carts ||--o{ cart_items : "holds"
    orders ||--o{ order_items : "includes"
    orders ||--o| payments : "settled_by"
    shopping_lists ||--o{ shopping_list_items : "contains"

    users {
        bigint id PK
        varchar email UK
        varchar role
        boolean active
    }
    categories {
        bigint id PK
        varchar name
        varchar slug UK
        int display_order
        boolean active
    }
    products {
        bigint id PK
        varchar sku UK
        bigint category_id FK
        decimal price
        decimal cost_price
        int stock_quantity
        varchar provenance
        boolean active
    }
    orders {
        bigint id PK
        varchar order_number UK
        bigint user_id FK
        decimal total_amount
        varchar order_status
        datetime created_at
    }
    payments {
        bigint id PK
        bigint order_id FK
        varchar gateway_order_id
        varchar gateway_payment_id
        varchar payment_status
    }
    webhook_events {
        bigint id PK
        varchar event_id UK
        varchar event_type
    }
```
