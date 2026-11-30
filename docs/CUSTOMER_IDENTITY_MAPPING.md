# BasketIQ — Customer Identity Mapping & Pseudonymization (Phase 3)

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**Implementation:** `ai-service/pipeline/identity_mapping.py` & `InternalAnalyticsController.java`  

---

## 1. Purpose

Analytical pipelines combine transaction logs across distinct sources (legacy benchmark `instacart_legacy`, synthetic supermarket `basketiq_synthetic`, and live operational checkout `basketiq_live_app`). Without strict source namespaces, `user_id = 1` in Instacart CSVs would falsely merge with `user_id = 1` in Spring Boot MySQL.

Phase 3 guarantees **disjoint canonical customer namespaces** and **zero PII exposure** across all analytics surfaces.

---

## 2. Namespace Rules (`canonicalize_customer_id`)

| Source Dataset | Input Customer ID | Canonical Customer Identifier | PII Included? |
| --- | --- | --- | --- |
| `instacart_legacy` | `1` .. `75` | `instacart_legacy:<id>` | None |
| `basketiq_synthetic` | `SYNTH-CUST-0001` .. `1000` | `basketiq_synthetic:SYNTH-CUST-XXXX` | None |
| `basketiq_live_app` | MySQL `users.id` | `app_user:<id>` (emitted directly by Java bridge) | **Strictly Zero PII** |
| Missing / Blank / Null | `None` / `NaN` | `<source_dataset>:anonymous` | None |

---

## 3. Live Application Bridge Security (`InternalAnalyticsController.java`)

- Endpoint `GET /api/internal/analytics/orders` requires `X-Internal-Service-Token` (`INTERNAL_SERVICE_SECRET`, constant-time verified by `InternalServiceAuthFilter`).
- Public shoppers and non-internal requests receive `401 Unauthorized`.
- The Java endpoint exports **only**:
  - `orderId`, `pseudonymousCustomerId` (`"app_user:" + order.getUser().getId()`), `transactionStatus`, `paymentStatus`, `totalAmount`, `currency`, `orderTimestamp`, `dayOfWeek`, `hourOfDay`, and item lines (`productId`, `sku`, `productName`, `categorySlug`, `quantity`, `unitPrice`, `costPrice`, `lineTotal`).
- **Explicitly excluded:** `email`, `fullName`, `phone`, `address`, `passwordHash`, JWT tokens, and Razorpay secrets.

---

## 4. Verification Summary

- `Phase3CatalogueAndBridgeTest` verifies that `/api/internal/analytics/orders` rejects unauthenticated callers (`401`) and never exposes `email`, `fullName`, `phone`, or `passwordHash` in JSON payloads.
- `test_phase3_pipeline.py` verifies disjoint customer ID prefixes and safe `anonymous` fallback on null/blank customer IDs.
