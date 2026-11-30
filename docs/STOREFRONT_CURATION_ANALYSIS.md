# BasketIQ Strategy B — Storefront Curation Analysis

**Status:** Proposal Pending Owner Approval (No catalogue or database changes applied)

**Objective:** Select the smallest curated storefront configuration (60, 80, or 100 products) that preserves all 10 categories, maximizes existing photorealistic WebP coverage (29/180), maintains meaningful FP-Growth / ECLAT / BVS recommendation & Meal-to-Cart functionality, and leaves the 180-product research catalogue and frozen artifacts completely intact.

## 1. Executive Comparison Matrix

| Metric | 60-Product (Actual: 63) | 80-Product (**Recommended**) | 100-Product | Full Research (180) |
|---|---:|---:|---:|---:|
| Storefront Products | 63 | **80** | 100 | 180 |
| Categories Represented | 10 / 10 | **10 / 10** | 10 / 10 | 10 / 10 |
| Verified WebP Images Retained | 29 (46.0%) | **29 (36.2%)** | 29 (29.0%) | 29 (16.1%) |
| Additional Images Required | 34 | **51** | 71 | 151 |
| FP-Growth Rules Fully Covered (164 total) | 101 (61.6%) | **147 (89.6%)** | 164 (100.0%) | 164 (100.0%) |
| ECLAT Rules Fully Covered (164 total) | 101 (61.6%) | **147 (89.6%)** | 164 (100.0%) | 164 (100.0%) |
| Rule-Participant SKUs Included (37 total) | 30 / 37 | **35 / 37** | 37 / 37 | 37 / 37 |
| Frequent Itemsets Covered (272 total) | 144 (52.9%) | **190 (69.9%)** | 219 (80.5%) | 272 (100.0%) |
| Antecedent SKUs with Active FBT | 27 | **32** | 34 | 37 |
| Tier 1 Homepage SKUs (12 total) | 12 / 12 | **12 / 12** | 12 / 12 | 12 / 12 |
| Tier 2 Faculty Demo SKUs (12 total) | 12 / 12 | **12 / 12** | 12 / 12 | 12 / 12 |
| Tier 4 Meal-to-Cart Priority SKUs (9 total) | 6 / 9 | **6 / 9** | 9 / 9 | 9 / 9 |
| Recipe Concepts Covered (30 in-catalogue) | 23 / 30 (76.7%) | **26 / 30 (86.7%)** | 26 / 30 (86.7%) | 30 / 30 (100.0%) |
| Required Recipe Concepts (26 in-catalogue) | 21 / 26 (80.8%) | **24 / 26 (92.3%)** | 24 / 26 (92.3%) | 26 / 26 (100.0%) |
| Curated Veg Dishes 100% Buildable (9 total) | 2 / 9 | **7 / 9** | 7 / 9 | 9 / 9 |

## 2. Category Distribution

| Category Slug | 60-Prod (63) | 80-Prod (**Rec.**) | 100-Prod | Full (180) | WebP Done |
|---|---:|---:|---:|---:|---:|
| `bakery-cereals` | 6 / 15 | **8 / 15** | 10 / 15 | 15 | 3 |
| `beverages` | 6 / 20 | **8 / 20** | 10 / 20 | 20 | 2 |
| `cooking-oils-spices` | 6 / 20 | **8 / 20** | 11 / 20 | 20 | 4 |
| `dairy-breakfast` | 6 / 20 | **8 / 20** | 10 / 20 | 20 | 3 |
| `fresh-produce` | 5 / 5 | **5 / 5** | 5 / 5 | 5 | 1 |
| `household-essentials` | 6 / 20 | **8 / 20** | 10 / 20 | 20 | 2 |
| `instant-ready-to-cook` | 6 / 15 | **8 / 15** | 10 / 15 | 15 | 1 |
| `personal-care` | 6 / 15 | **8 / 15** | 10 / 15 | 15 | 1 |
| `snacks-packaged-foods` | 6 / 25 | **8 / 25** | 10 / 25 | 25 | 2 |
| `staples-essentials` | 10 / 25 | **11 / 25** | 14 / 25 | 25 | 10 |

## 3. Recommendation: 80-Product Curated Storefront

The **80-product configuration** offers the strongest balance between visual completeness and market-basket functionality:

- **Why not 60 (63)?** Missing `BIQ-020` (Iodized Salt) and `BIQ-099` (Coriander Powder) drops buildable curated recipes from 7/9 down to 2/9, and drops association-rule coverage to 61.6% (101/164 rules).

- **Why 80?** Captures **89.6% (147/164)** of both FP-Growth and ECLAT rules, **92.3% (24/26)** of required recipe ingredients (**7/9** full curated vegetarian dishes), **100% of Tier 1 & Tier 2 demo SKUs**, and all 10 categories (8–11 items each, plus all 5 in Fresh Produce), while requiring only **51** additional images (vs. 71 for 100-product and 151 for 180-product).

- **Why not 100?** Expanding from 80 to 100 adds 20 extra images to source/render (+39% imagery effort) while yielding **0** additional buildable curated recipes (still 7/9) and **0%** gain in ingredient coverage (still 92.3%), for only +10.4% rule coverage.

- **Scientific Integrity:** All 180 products, historical orders, synthetic/Instacart/UCI datasets, FP-Growth/ECLAT/RFM/K-Means/BVS models, and frozen protocol hashes remain untouched. Storefront filtering will be implemented reversibly via a `storefrontVisible` flag only after owner approval.

## 4. Exact Retained & Hidden SKU Lists (Recommended: 80-Product Configuration)

### 4.1 Retained SKUs — 80 Products (29 WebP Ready + 51 Additional Images Needed)

| SKU | Product Name | Category | Tier | Image Status |
|---|---|---|---:|---|
| `BIQ-001` | Premium Aged Basmati Rice — 1 kg | `staples-essentials` | T1 | WebP Ready |
| `BIQ-002` | Royal Basmati Rice Family Pack — 5 kg | `staples-essentials` | T2 | WebP Ready |
| `BIQ-003` | Daily Sona Masoori Rice — 5 kg | `staples-essentials` | T2 | WebP Ready |
| `BIQ-004` | Brown Basmati Wholegrain Rice — 1 kg | `staples-essentials` | T5 | WebP Ready |
| `BIQ-005` | Whole Wheat Chakki Atta — 5 kg | `staples-essentials` | T2 | WebP Ready |
| `BIQ-006` | Whole Wheat Chakki Atta Value Pack — 10 kg | `staples-essentials` | T5 | WebP Ready |
| `BIQ-010` | Bombay Rava Sooji — 1 kg | `staples-essentials` | T5 | WebP Ready |
| `BIQ-011` | Unpolished Toor Dal (Arhar) — 1 kg | `staples-essentials` | T1 | WebP Ready |
| `BIQ-013` | Red Masoor Dal Split — 1 kg | `staples-essentials` | T4 | WebP Ready |
| `BIQ-018` | Refined White Cane Sugar — 1 kg | `staples-essentials` | T3 | WebP Ready |
| `BIQ-020` | Vacuum Evaporated Iodized Salt — 1 kg | `staples-essentials` | T3 | Needs Image |
| `BIQ-026` | Classic Salted Potato Chips — 50 g | `snacks-packaged-foods` | T1 | WebP Ready |
| `BIQ-030` | Crispy Salted Tea Crackers — 200 g | `snacks-packaged-foods` | T3 | Needs Image |
| `BIQ-031` | Original Glucose Energy Biscuits — 250 g | `snacks-packaged-foods` | T3 | Needs Image |
| `BIQ-034` | Light Classic Marie Biscuits — 250 g | `snacks-packaged-foods` | T3 | Needs Image |
| `BIQ-035` | Dark Chocolate Chip Cookies — 200 g | `snacks-packaged-foods` | T5 | Needs Image |
| `BIQ-039` | Bikaneri Crispy Bhujia — 400 g | `snacks-packaged-foods` | T3 | Needs Image |
| `BIQ-042` | Classic Butter Salted Popcorn — 90 g | `snacks-packaged-foods` | T5 | Needs Image |
| `BIQ-047` | Smooth Dairy Milk Chocolate Bar — 50 g | `snacks-packaged-foods` | T1 | WebP Ready |
| `BIQ-051` | Pasteurised Toned Fresh Milk — 500 ml | `dairy-breakfast` | T1 | WebP Ready |
| `BIQ-052` | Full Cream Gold Milk — 1 L | `dairy-breakfast` | T2 | WebP Ready |
| `BIQ-054` | Classic Salted Table Butter — 100 g | `dairy-breakfast` | T2 | WebP Ready |
| `BIQ-055` | Family Pack Salted Butter — 500 g | `dairy-breakfast` | T5 | Needs Image |
| `BIQ-060` | Fresh Malai Cottage Paneer — 200 g | `dairy-breakfast` | T3 | Needs Image |
| `BIQ-062` | Thick Natural Set Curd (Dahi) — 400 g | `dairy-breakfast` | T4 | Needs Image |
| `BIQ-064` | Alphonso Mango Fruit Yogurt — 100 g | `dairy-breakfast` | T3 | Needs Image |
| `BIQ-070` | Farm Fresh Brown Eggs (Pack of 6) — 6 pcs | `dairy-breakfast` | T5 | Needs Image |
| `BIQ-071` | Assam Strong CTC Black Tea — 250 g | `beverages` | T1 | WebP Ready |
| `BIQ-073` | Darjeeling First Flush Leaf Tea — 250 g | `beverages` | T5 | Needs Image |
| `BIQ-076` | Classic Granulated Instant Coffee — 100 g | `beverages` | T2 | WebP Ready |
| `BIQ-077` | Rich Instant Coffee Pouch — 50 g | `beverages` | T5 | Needs Image |
| `BIQ-079` | Unsweetened Cold Brew Coffee Can — 250 ml | `beverages` | T5 | Needs Image |
| `BIQ-080` | Alphonso Mango Fruit Juice — 1 L | `beverages` | T4 | Needs Image |
| `BIQ-084` | Sparkling Nimbu Lemon Drink — 750 ml | `beverages` | T5 | Needs Image |
| `BIQ-085` | Classic Fizzy Cola Bottle — 750 ml | `beverages` | T5 | Needs Image |
| `BIQ-091` | Refined Sunflower Cooking Oil — 1 L | `cooking-oils-spices` | T2 | WebP Ready |
| `BIQ-095` | Pure Bilona Desi Cow Ghee — 500 ml | `cooking-oils-spices` | T1 | WebP Ready |
| `BIQ-097` | Salem High-Curcumin Turmeric Powder — 200 g | `cooking-oils-spices` | T2 | WebP Ready |
| `BIQ-098` | Kashmiri Lal Mirch Chilli Powder — 200 g | `cooking-oils-spices` | T2 | WebP Ready |
| `BIQ-099` | Roasted Coriander Dhaniya Powder — 200 g | `cooking-oils-spices` | T3 | Needs Image |
| `BIQ-100` | Whole Cumin Seeds (Jeera) — 200 g | `cooking-oils-spices` | T3 | Needs Image |
| `BIQ-101` | Royal Garam Masala Powder — 100 g | `cooking-oils-spices` | T3 | Needs Image |
| `BIQ-102` | Udupi Sambar Masala Powder — 100 g | `cooking-oils-spices` | T3 | Needs Image |
| `BIQ-111` | Classic Masala Instant Noodles — 70 g | `instant-ready-to-cook` | T1 | WebP Ready |
| `BIQ-112` | Classic Masala Noodles 4-Pack — 280 g | `instant-ready-to-cook` | T5 | Needs Image |
| `BIQ-114` | Durum Wheat Penne Rigate Pasta — 500 g | `instant-ready-to-cook` | T5 | Needs Image |
| `BIQ-117` | Instant Khatta Meetha Poha Cup — 80 g | `instant-ready-to-cook` | T5 | Needs Image |
| `BIQ-118` | Instant Vegetable Upma Mix — 200 g | `instant-ready-to-cook` | T4 | Needs Image |
| `BIQ-119` | Crispy Dosa Instant Mix — 500 g | `instant-ready-to-cook` | T5 | Needs Image |
| `BIQ-121` | Paneer Makhani Ready Cooking Gravy — 250 g | `instant-ready-to-cook` | T5 | Needs Image |
| `BIQ-122` | Sweet Corn Vegetable Soup Mix — 50 g | `instant-ready-to-cook` | T5 | Needs Image |
| `BIQ-126` | Active Clean Detergent Powder — 1 kg | `household-essentials` | T1 | WebP Ready |
| `BIQ-127` | Front Load Liquid Detergent — 1 L | `household-essentials` | T2 | WebP Ready |
| `BIQ-128` | Morning Fresh Fabric Conditioner — 500 ml | `household-essentials` | T3 | Needs Image |
| `BIQ-129` | Active Lemon Dishwashing Liquid — 500 ml | `household-essentials` | T3 | Needs Image |
| `BIQ-131` | Pine Disinfectant Floor Cleaner — 1 L | `household-essentials` | T3 | Needs Image |
| `BIQ-132` | Thick Citrus Toilet Bowl Cleaner — 500 ml | `household-essentials` | T3 | Needs Image |
| `BIQ-134` | 2-Ply Absorbent Kitchen Towels — 2 pcs | `household-essentials` | T3 | Needs Image |
| `BIQ-137` | Heavy Duty Kitchen Scrub Pads (3) — 3 pcs | `household-essentials` | T3 | Needs Image |
| `BIQ-146` | Herbal Mint Complete Toothpaste — 150 g | `personal-care` | T1 | WebP Ready |
| `BIQ-148` | Ultra-Soft Bristle Toothbrush (2) — 2 pcs | `personal-care` | T5 | Needs Image |
| `BIQ-149` | Tea Tree Anti-Dandruff Shampoo — 340 ml | `personal-care` | T5 | Needs Image |
| `BIQ-150` | Argan Smooth Silk Conditioner — 180 ml | `personal-care` | T5 | Needs Image |
| `BIQ-152` | Mysore Sandalwood Bath Soap — 125 g | `personal-care` | T5 | Needs Image |
| `BIQ-154` | Neem & Tulsi Liquid Handwash — 250 ml | `personal-care` | T5 | Needs Image |
| `BIQ-155` | Aloe & Cucumber Gentle Face Wash — 100 ml | `personal-care` | T5 | Needs Image |
| `BIQ-156` | Citrus Mint Refreshing Body Wash — 250 ml | `personal-care` | T5 | Needs Image |
| `BIQ-161` | Classic White Sandwich Bread — 400 g | `bakery-cereals` | T1 | WebP Ready |
| `BIQ-162` | 100% Whole Wheat Brown Bread — 400 g | `bakery-cereals` | T3 | Needs Image |
| `BIQ-166` | Original Golden Cornflakes — 475 g | `bakery-cereals` | T2 | WebP Ready |
| `BIQ-167` | Hearty Wholegrain Rolled Oats — 1 kg | `bakery-cereals` | T5 | Needs Image |
| `BIQ-170` | Mixed Fruit Jam Jar — 500 g | `bakery-cereals` | T5 | Needs Image |
| `BIQ-171` | Creamy Unsweetened Peanut Butter — 340 g | `bakery-cereals` | T5 | Needs Image |
| `BIQ-173` | Pure Multiflora Forest Honey — 500 g | `bakery-cereals` | T2 | WebP Ready |
| `BIQ-174` | Crispy Cardamom Tea Rusk — 300 g | `bakery-cereals` | T3 | Needs Image |
| `BIQ-176` | Himachali Royal Red Apples — 1 kg | `fresh-produce` | T1 | WebP Ready |
| `BIQ-177` | Fresh Robusta Bananas (6 pcs) — 6 pcs | `fresh-produce` | T4 | Needs Image |
| `BIQ-178` | Farm Fresh Hybrid Tomatoes — 1 kg | `fresh-produce` | T3 | Needs Image |
| `BIQ-179` | Everyday Table Potatoes — 1 kg | `fresh-produce` | T4 | Needs Image |
| `BIQ-180` | Nashik Red Cooking Onions — 1 kg | `fresh-produce` | T3 | Needs Image |

### 4.2 Hidden SKUs (Preserved in Research Catalogue) — 100 Products

`BIQ-007`, `BIQ-008`, `BIQ-009`, `BIQ-012`, `BIQ-014`, `BIQ-015`, `BIQ-016`, `BIQ-017`, `BIQ-019`, `BIQ-021`, `BIQ-022`, `BIQ-023`, `BIQ-024`, `BIQ-025`, `BIQ-027`, `BIQ-028`, `BIQ-029`, `BIQ-032`, `BIQ-033`, `BIQ-036`, `BIQ-037`, `BIQ-038`, `BIQ-040`, `BIQ-041`, `BIQ-043`, `BIQ-044`, `BIQ-045`, `BIQ-046`, `BIQ-048`, `BIQ-049`, `BIQ-050`, `BIQ-053`, `BIQ-056`, `BIQ-057`, `BIQ-058`, `BIQ-059`, `BIQ-061`, `BIQ-063`, `BIQ-065`, `BIQ-066`, `BIQ-067`, `BIQ-068`, `BIQ-069`, `BIQ-072`, `BIQ-074`, `BIQ-075`, `BIQ-078`, `BIQ-081`, `BIQ-082`, `BIQ-083`, `BIQ-086`, `BIQ-087`, `BIQ-088`, `BIQ-089`, `BIQ-090`, `BIQ-092`, `BIQ-093`, `BIQ-094`, `BIQ-096`, `BIQ-103`, `BIQ-104`, `BIQ-105`, `BIQ-106`, `BIQ-107`, `BIQ-108`, `BIQ-109`, `BIQ-110`, `BIQ-113`, `BIQ-115`, `BIQ-116`, `BIQ-120`, `BIQ-123`, `BIQ-124`, `BIQ-125`, `BIQ-130`, `BIQ-133`, `BIQ-135`, `BIQ-136`, `BIQ-138`, `BIQ-139`, `BIQ-140`, `BIQ-141`, `BIQ-142`, `BIQ-143`, `BIQ-144`, `BIQ-145`, `BIQ-147`, `BIQ-151`, `BIQ-153`, `BIQ-157`, `BIQ-158`, `BIQ-159`, `BIQ-160`, `BIQ-163`, `BIQ-164`, `BIQ-165`, `BIQ-168`, `BIQ-169`, `BIQ-172`, `BIQ-175`

## 5. Appendix: 60-Product (63) & 100-Product Retained SKU Lists

### 5.1 60-Product Config (Actual 63 Retained / 117 Hidden — 34 Images Needed)

**Retained (63):** `BIQ-001`, `BIQ-002`, `BIQ-003`, `BIQ-004`, `BIQ-005`, `BIQ-006`, `BIQ-010`, `BIQ-011`, `BIQ-013`, `BIQ-018`, `BIQ-026`, `BIQ-030`, `BIQ-031`, `BIQ-034`, `BIQ-039`, `BIQ-047`, `BIQ-051`, `BIQ-052`, `BIQ-054`, `BIQ-060`, `BIQ-062`, `BIQ-064`, `BIQ-071`, `BIQ-076`, `BIQ-077`, `BIQ-080`, `BIQ-084`, `BIQ-085`, `BIQ-091`, `BIQ-095`, `BIQ-097`, `BIQ-098`, `BIQ-100`, `BIQ-101`, `BIQ-111`, `BIQ-112`, `BIQ-114`, `BIQ-117`, `BIQ-118`, `BIQ-122`, `BIQ-126`, `BIQ-127`, `BIQ-131`, `BIQ-132`, `BIQ-134`, `BIQ-137`, `BIQ-146`, `BIQ-149`, `BIQ-150`, `BIQ-152`, `BIQ-154`, `BIQ-155`, `BIQ-161`, `BIQ-162`, `BIQ-166`, `BIQ-167`, `BIQ-173`, `BIQ-174`, `BIQ-176`, `BIQ-177`, `BIQ-178`, `BIQ-179`, `BIQ-180`

**Needs Image (34):** `BIQ-030`, `BIQ-031`, `BIQ-034`, `BIQ-039`, `BIQ-060`, `BIQ-062`, `BIQ-064`, `BIQ-077`, `BIQ-080`, `BIQ-084`, `BIQ-085`, `BIQ-100`, `BIQ-101`, `BIQ-112`, `BIQ-114`, `BIQ-117`, `BIQ-118`, `BIQ-122`, `BIQ-131`, `BIQ-132`, `BIQ-134`, `BIQ-137`, `BIQ-149`, `BIQ-150`, `BIQ-152`, `BIQ-154`, `BIQ-155`, `BIQ-162`, `BIQ-167`, `BIQ-174`, `BIQ-177`, `BIQ-178`, `BIQ-179`, `BIQ-180`

### 5.2 100-Product Config (100 Retained / 80 Hidden — 71 Images Needed)

**Retained (100):** `BIQ-001`, `BIQ-002`, `BIQ-003`, `BIQ-004`, `BIQ-005`, `BIQ-006`, `BIQ-008`, `BIQ-010`, `BIQ-011`, `BIQ-012`, `BIQ-013`, `BIQ-014`, `BIQ-018`, `BIQ-020`, `BIQ-026`, `BIQ-027`, `BIQ-030`, `BIQ-031`, `BIQ-034`, `BIQ-035`, `BIQ-039`, `BIQ-042`, `BIQ-045`, `BIQ-047`, `BIQ-051`, `BIQ-052`, `BIQ-054`, `BIQ-055`, `BIQ-059`, `BIQ-060`, `BIQ-062`, `BIQ-064`, `BIQ-065`, `BIQ-070`, `BIQ-071`, `BIQ-072`, `BIQ-073`, `BIQ-076`, `BIQ-077`, `BIQ-079`, `BIQ-080`, `BIQ-084`, `BIQ-085`, `BIQ-087`, `BIQ-091`, `BIQ-092`, `BIQ-095`, `BIQ-097`, `BIQ-098`, `BIQ-099`, `BIQ-100`, `BIQ-101`, `BIQ-102`, `BIQ-108`, `BIQ-109`, `BIQ-111`, `BIQ-112`, `BIQ-114`, `BIQ-116`, `BIQ-117`, `BIQ-118`, `BIQ-119`, `BIQ-121`, `BIQ-122`, `BIQ-123`, `BIQ-126`, `BIQ-127`, `BIQ-128`, `BIQ-129`, `BIQ-130`, `BIQ-131`, `BIQ-132`, `BIQ-134`, `BIQ-137`, `BIQ-143`, `BIQ-146`, `BIQ-148`, `BIQ-149`, `BIQ-150`, `BIQ-151`, `BIQ-152`, `BIQ-154`, `BIQ-155`, `BIQ-156`, `BIQ-159`, `BIQ-161`, `BIQ-162`, `BIQ-163`, `BIQ-166`, `BIQ-167`, `BIQ-170`, `BIQ-171`, `BIQ-172`, `BIQ-173`, `BIQ-174`, `BIQ-176`, `BIQ-177`, `BIQ-178`, `BIQ-179`, `BIQ-180`

**Needs Image (71):** `BIQ-008`, `BIQ-012`, `BIQ-014`, `BIQ-020`, `BIQ-027`, `BIQ-030`, `BIQ-031`, `BIQ-034`, `BIQ-035`, `BIQ-039`, `BIQ-042`, `BIQ-045`, `BIQ-055`, `BIQ-059`, `BIQ-060`, `BIQ-062`, `BIQ-064`, `BIQ-065`, `BIQ-070`, `BIQ-072`, `BIQ-073`, `BIQ-077`, `BIQ-079`, `BIQ-080`, `BIQ-084`, `BIQ-085`, `BIQ-087`, `BIQ-092`, `BIQ-099`, `BIQ-100`, `BIQ-101`, `BIQ-102`, `BIQ-108`, `BIQ-109`, `BIQ-112`, `BIQ-114`, `BIQ-116`, `BIQ-117`, `BIQ-118`, `BIQ-119`, `BIQ-121`, `BIQ-122`, `BIQ-123`, `BIQ-128`, `BIQ-129`, `BIQ-130`, `BIQ-131`, `BIQ-132`, `BIQ-134`, `BIQ-137`, `BIQ-143`, `BIQ-148`, `BIQ-149`, `BIQ-150`, `BIQ-151`, `BIQ-152`, `BIQ-154`, `BIQ-155`, `BIQ-156`, `BIQ-159`, `BIQ-162`, `BIQ-163`, `BIQ-167`, `BIQ-170`, `BIQ-171`, `BIQ-172`, `BIQ-174`, `BIQ-177`, `BIQ-178`, `BIQ-179`, `BIQ-180`
