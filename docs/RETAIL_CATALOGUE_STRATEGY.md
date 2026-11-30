# BasketIQ — Retail Catalogue Transformation & Historical Data Safety Strategy

**Status:** Executed in Phase 3 (Flyway `V3` + 180-SKU Indian Supermarket Catalogue + `product_external_mapping` + Local SVG Assets). See [BASKETIQ_CATALOGUE.md](./BASKETIQ_CATALOGUE.md) and [DATABASE_MIGRATION_REPORT.md](./DATABASE_MIGRATION_REPORT.md).

---

## 1. Current State & Problem Diagnosis

1. **Over-Index on Fresh Produce:** In [V2__seed_initial_data.sql](file:///c:/Users/91799/Desktop/mba1/backend/src/main/resources/db/migration/V2__seed_initial_data.sql), 8 of 30 seeded products (`id` 1–8) are fresh vegetables, and Category 8 (`Snacks & Beverages`) has **zero** products.
2. **Missing Supermarket Categories & Margins:** Household Essentials, Personal Care, Instant & Ready-to-Cook Foods, and Beverages have no live items; `products` table lacks `cost_price` / `profit_margin` columns needed for Phase 6 profitability scoring.
3. **Identity Collision Risk (Issue D):** Current [products.csv](file:///c:/Users/91799/Desktop/mba1/ai-service/dataset/products.csv) (`product_id` 1..30) was synthetically aligned 1-to-1 with `V2__seed_initial_data.sql` (`id` 1..30) under slightly different names (`Organic Roma Tomatoes` vs. `Fresh Red Tomatoes (Tamatar)`). Replacing `products` IDs `1..30` in place with biscuits, chips, or detergents would **corrupt historical `order_items` foreign keys** and falsify historical association patterns (e.g., turning tomato-onion-paneer co-purchases into unrelated snack co-purchases).

---

## 2. Target Premium Indian Supermarket Taxonomy (10 Categories)

1. **Staples & Essentials** (Basmati rice, whole wheat atta, toor/moong dal, sugar, salt, poha, rava, chickpeas)
2. **Snacks & Packaged Foods** (Potato chips, biscuits, cookies, namkeen, popcorn, crackers, chocolates)
3. **Dairy & Breakfast** (Bread, butter, jam, milk, cheese, paneer, oats, cornflakes, curd)
4. **Beverages** (Tea, coffee, fruit juice, soft drinks, packaged drinking water)
5. **Cooking Oils & Spices** (Sunflower oil, groundnut oil, ghee, turmeric, chilli powder, garam masala, tomato ketchup, sauces)
6. **Instant & Ready-to-Cook Foods** (Instant noodles, pasta, vermicelli, instant poha, ready-to-cook mixes)
7. **Household Essentials** (Laundry detergent, fabric conditioner, dishwashing liquid, floor cleaner, kitchen tissues)
8. **Personal Care** (Toothpaste, toothbrush, shampoo, bath soap, handwash)
9. **Bakery & Cereals** (Whole wheat bread, pav buns, rusks, muesli)
10. **Fresh Produce** *(supporting category)* (Tomatoes, onions, potatoes, garlic, ginger, capsicum, coriander, chillies)

---

## 3. INR Pricing & Integrity Rules

- All prices stored in `DECIMAL(10, 2)` INR and formatted via `formatINR()` (`₹`, `en-IN` grouping).
- Coherent Indian retail pack sizes (`100 g`, `250 g`, `500 g`, `1 kg`, `5 kg`, `200 ml`, `500 ml`, `1 L`, `Pack of 6`).
- Seeded prices are explicitly documented as **demonstration retail prices** (not live market feeds).
- No fabricated ratings, review counts, sales counters, or fake percentage discounts.

---

## 4. Safe Migration & Identity-Mapping Plan (For Phase 3)

1. **Preserve Existing Primary Keys (`1..30`):** Never overwrite or delete `products` IDs `1..30` that may already be referenced by `order_items`, `cart_items`, `reviews`, or `shopping_list_items`.
2. **Additive Flyway Migration (`V3+`):**
   - Add `cost_price DECIMAL(10, 2)` and `is_demo_price BOOLEAN` metadata to `products`.
   - Add new categories (`Instant & Ready-to-Cook Foods`, `Household Essentials`, `Personal Care`, etc.) and insert new supermarket SKUs with **new IDs (`31+`)**.
   - Create `product_external_mapping` table `(id, source_system, external_product_id, external_product_name, product_id, mapping_type, verified)`.
3. **Separate Historical Research Dataset vs. Store Demonstration:**
   - Keep [orders.csv](file:///c:/Users/91799/Desktop/mba1/ai-service/dataset/orders.csv) / [order_products__prior.csv](file:///c:/Users/91799/Desktop/mba1/ai-service/dataset/order_products__prior.csv) strictly mapped to their true culinary items (`1..30`) via `product_external_mapping`—never remap historical tomato rows to snacks.
   - Any expanded Indian supermarket transaction benchmark (if generated for demonstrating cross-category snacks/beverages/household rules) must be stored separately under `data/processed/` with **explicit synthetic provenance metadata** and kept strictly separate from real/Kaggle Instacart runs.
