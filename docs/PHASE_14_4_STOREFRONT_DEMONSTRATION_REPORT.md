# BasketIQ Phase 14.4 — Payment-Free Smart Supermarket & Personalization Demonstration Report

**Institution:** KL University | **Department:** CSE-1 | **Batch:** 95 | **Use-Case ID:** DSCI-07  
**Project Title:** Market Basket Analysis and Association-Rule Mining (`BasketIQ — Smarter baskets. Better decisions.`)  
**Phase:** 14.4 — Payment-Free Smart Supermarket & Personalization Demonstration  
**Date:** 2026-11-27

---

## 1. Executive Summary

Phase 14.4 transforms the BasketIQ shopping basket (`CartDrawer.jsx`) into a live, payment-free demonstration of **Enhanced Market Basket Analysis & Personalization**, while preserving the 80-product storefront, 180 research SKUs, product imagery, categories, search, and existing order/payment isolation.

---

## 2. Implemented Architecture & Isolation Guarantees

| Layer | File | Purpose |
| :--- | :--- | :--- |
| **Isolated Entities & Repo** | [DemoTransaction.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/demo/DemoTransaction.java), [DemoTransactionItem.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/demo/DemoTransactionItem.java), [DemoTransactionRepository.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/demo/DemoTransactionRepository.java) | Dedicated `demo_transactions` and `demo_transaction_items` tables (`status = DEMO_SIMULATED`, unique `demoNumber = DEMO-TX-...`, idempotency key) completely isolated from `orders`, `payments`, and `products.stock_quantity` |
| **Demo Service & Controller** | [DemoService.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/demo/DemoService.java), [DemoController.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/demo/DemoController.java), [SecurityConfig.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/config/SecurityConfig.java) | `@PreAuthorize("isAuthenticated()")` on `POST /api/demo/simulate-purchase` & `GET /api/demo/history`; deterministic profiles (`DEMO_NEW`, `DEMO_LIMITED`, `DEMO_ESTABLISHED`, `MY_ACCOUNT`); live `enhanced_mba` + `traditional_mba` scoring grouped into `Enhanced BVS`, `Traditional`, `Bought Together`, `Personalized`, and `Novelty` |
| **Live Customer History Bridge** | [RecommendationController.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/recommendation/RecommendationController.java) | Delegates `buildLiveCustomerHistory` to `DemoService.buildProfileHistory(principal, "MY_ACCOUNT")`, merging eligible completed `Order`s and isolated `DemoTransaction`s |
| **Storefront Basket UI** | [CartDrawer.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/CartDrawer.jsx) | Profile switcher, 5 MBA recommendation tabs, `Analyst Mode` BVS component breakdown (`A, R, P, S, N, T`), supporting rule explanations, honest no-rule/cold-start states, and `Complete Demo Basket (No Payment)` button with zero card/UPI/address prompts |
| **Acceptance Tests** | [DemoControllerTest.java](file:///c:/Users/91799/Desktop/mba1/backend/src/test/java/com/smartgrocery/demo/DemoControllerTest.java) | Verifies unauthenticated rejection (`403`), idempotent demo simulation, zero mutation of `orders` count and `Product.stockQuantity`, and deterministic profile differentiation |

---

## 3. Database & Persistence Notes

- **Active Local Profile:** Verified using the local **H2** profile (`start_basketiq_local.ps1`) and isolated `test` profile.
- **Persistence Limitation (H2):** H2 in-memory storage resets when the local Spring Boot server restarts; production MySQL (`basketiq_dev` / `MYSQL94` on port `3306`) remains owner-credentialed and unmodified per Phase 14.1 instructions.
- **Frozen Research & Operational Isolation:** Simulated demo purchases never write to `data/artifacts/phase9*` or `data/artifacts/operational/`.

---

## 4. Verification Summary

- **Java `mvn test`:** **73 passed, 0 failed** (including `DemoControllerTest`).
- **Python `pytest`:** **105 passed, 0 failed**.
- **Frontend `vite build`:** **1,606` modules built cleanly (`13.19s`).
- **Frozen Artifact Integrity:** All 5 frozen Phase 9 / dataset SHA-256 hashes verified unchanged.
- **Live Browser E2E (`http://localhost:5173/catalogue` → `Your Shopping Basket`):**
  - **2-Customer Profile Comparison (same basket: `Premium Aged Basmati Rice 1 kg`):**
    - `New Customer (Cold-Start)` (`NO_HISTORY`, `0 orders`): `#1 Pure Bilona Desi Cow Ghee` (`BVS 52.65`, `A:0.45 | R:N/A | P:0.62 | S:0.94 | N:0.20 | T:N/A`).
    - `Returning Customer (Established)` (`ESTABLISHED_HISTORY`, `6 orders`): `#1 Refined White Cane Sugar` (`BVS 51.96`, `A:0.53 | R:0.62 | P:0.17 | S:0.97 | N:0.32 | T:N/A`); `Personalized` tab populated with 3 history-ranked picks.
  - **Payment-Free Demo Simulation:** Zero card/UPI/address inputs requested; `POST /api/demo/simulate-purchase` (`200`) created `DEMO-TX-1F35545D`, updated `My Authenticated Account` from `NO_HISTORY (0 orders)` to `LIMITED_HISTORY (1 orders)`, `GET /api/demo/profiles` returned `200`, and basket recommendations refreshed dynamically.
  - **Mobile (`390×844`):** Storefront (`/catalogue`) and `Your Shopping Basket` drawer (`w-full max-w-md pl-4`) verified with zero horizontal overflow or right-edge clipping (`step_38_shot_1_mobile_basket_drawer_fixed_390x844.png`).
