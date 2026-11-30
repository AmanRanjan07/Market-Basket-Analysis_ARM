# BasketIQ — Synthetic Dataset Methodology (Dataset C — Phase 3)

**Project:** Market-Basket Analysis and Association-Rule Mining (**BasketIQ**)  
**Generator Module:** `ai-service/pipeline/synthetic_generator.py`  
**Function:** `generate_synthetic_dataset(output_dir, num_customers=1000, num_transactions=10000, months=12, seed=42)`  
**Catalogue Source:** `backend/src/main/resources/catalogue/basketiq_catalogue_v1.json` (`180` Indian supermarket SKUs across `10` categories)  

---

## 1. Scientific Motivation & Transparency

Original `ai-service/dataset/` (Dataset A) provides only `300` relative-timestamp orders across `30` basic US-style products with zero INR pricing, zero cost margins, zero cancellation statuses, and zero calendar dates. Without augmenting Dataset A responsibly, Phase 4–9 research metrics (profitability, temporal habits, cancellation filtering, 180-SKU coverage) cannot be benchmarked realistically.

Dataset C (`basketiq_synthetic`) solves this **with strict provenance isolation**:
- Every row in `orders.csv` sets `is_synthetic = True`.
- Synthetic records are stored strictly in `data/processed/basketiq_synthetic/` and never overwrite `ai-service/dataset/` or live MySQL `orders`.
- Generated using fixed PRNG seed (`np.random.default_rng(42)`) for 100% reproducible outputs.

---

## 2. Simulated Indian Supermarket Shopping Contexts (`SHOPPING_CONTEXTS`)

Baskets are sampled over 9 structured Indian retail mission archetypes rather than independent uniform random coin flips, creating realistic multi-category co-occurrence and time-of-day correlations (`IST_TZ = UTC+05:30`):

| Shopping Context | Sampling Probability | Active Hours (`IST`) | Anchor SKUs / Categories |
| --- | ---: | --- | --- |
| `monthly_grocery` | `0.16` | `10–20` | Basmati Rice (`BIQ-001`), Chakki Atta (`BIQ-005`), Dals, Mustard Oil, Surf/Vim |
| `breakfast` | `0.14` | `07–11` | Whole Wheat Bread (`BIQ-161`), Multigrain Bread (`BIQ-162`), Eggs, Toned Milk, Oats, Coffee |
| `cooking_essentials` | `0.14` | `09–20` | Cooking oils, Turmeric/Chilli/Garam Masala (`BIQ-097`..`BIQ-101`), Paneer (`BIQ-060`), Onion/Potato |
| `snacks` | `0.13` | `16–22` | Salted/Masala Chips (`BIQ-026`, `BIQ-027`), Cola/Soft Drinks, Bhujia, Makhanas |
| `tea_time` | `0.12` | `15–19` | Assam CTC Tea (`BIQ-071`), Green Tea, Milk, Biscuits/Rusks |
| `personal_care` | `0.08` | `10–21` | Bath Soaps, Shampoos, Toothpaste, Personal & Household care |
| `household_cleaning` | `0.08` | `10–20` | Detergents, Dishwash, Floor/Toilet Cleaners |
| `instant_food` | `0.08` | `12–22` | Noodles, Pasta, Ready Mixes, Soy Sauce, Cheese |
| `mixed_general` | `0.07` | `08–21` | Broad exploratory baskets across all 10 aisles |

---

## 3. Generated Dataset Metrics (`seed=42`, Verified Run)

- **Time Window (`Asia/Kolkata`):** `2025-11-05 07:57:37+05:30` to `2026-10-31 19:42:47+05:30` (12 months).
- **Volume:** `10,000` transactions generated across `976` active synthetic customers (`SYNTH-CUST-XXXX`) and `50,429` total line items covering all `180` SKUs (`BIQ-001`..`BIQ-180`).
- **Realistic Non-Completed Outcomes:** Includes `305` `CANCELLED` and `170` `PAYMENT_FAILED` orders (`475` total non-completed orders / `2,426` items) so Phase 3 preprocessing can demonstrate mathematically exact cancellation exclusion (`9,525` clean completed baskets / `48,003` clean items).
- **Commercials:** Item `unit_price` and `cost_price` (`SYNTHETIC_DEMO`, `currency = INR`) come directly from `basketiq_catalogue_v1.json`, preserving realistic gross margins for Phase 5 profitability scoring.
