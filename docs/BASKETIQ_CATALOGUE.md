# BasketIQ Indian Supermarket Catalogue Specification

**Source of Truth:** [basketiq_catalogue_v1.json](file:///c:/Users/91799/Desktop/mba1/backend/src/main/resources/catalogue/basketiq_catalogue_v1.json)  
**Currency:** Indian Rupees (`INR` / `₹`, formatted via `en-IN` locale)  
**Pricing Provenance:** Demonstration retail prices (`provenance = BASKETIQ_DEMO`) and explicitly synthetic demo cost prices (`cost_price_source = SYNTHETIC_DEMO`).

---

## Category Distribution (10 Active Categories · 180 Active SKUs)

| Order | Category Name | Slug | SKUs | SKU Range | Price Range (₹) | Avg Gross Margin (%) |
|---:|---|---|---:|---|---|---:|
| 1 | Staples & Essentials | `staples-essentials` | 25 | `BIQ-001`–`BIQ-025` | ₹28.00 – ₹699.00 | ~17–24% |
| 2 | Snacks & Packaged Foods | `snacks-packaged-foods` | 25 | `BIQ-026`–`BIQ-050` | ₹20.00 – ₹125.00 | ~25–31% |
| 3 | Dairy & Breakfast | `dairy-breakfast` | 20 | `BIQ-051`–`BIQ-070` | ₹20.00 – ₹285.00 | ~15–26% |
| 4 | Beverages | `beverages` | 20 | `BIQ-071`–`BIQ-090` | ₹20.00 – ₹255.00 | ~22–35% |
| 5 | Cooking Oils & Spices | `cooking-oils-spices` | 20 | `BIQ-091`–`BIQ-110` | ₹38.00 – ₹495.00 | ~16–32% |
| 6 | Instant & Ready-to-Cook Foods | `instant-ready-to-cook` | 15 | `BIQ-111`–`BIQ-125` | ₹15.00 – ₹135.00 | ~22–31% |
| 7 | Household Essentials | `household-essentials` | 20 | `BIQ-126`–`BIQ-145` | ₹28.00 – ₹245.00 | ~27–36% |
| 8 | Personal Care | `personal-care` | 15 | `BIQ-146`–`BIQ-160` | ₹55.00 – ₹235.00 | ~29–36% |
| 9 | Bakery & Cereals | `bakery-cereals` | 15 | `BIQ-161`–`BIQ-175` | ₹35.00 – ₹275.00 | ~23–29% |
| 10 | Fresh Produce *(supporting)* | `fresh-produce` | 5 | `BIQ-176`–`BIQ-180` | ₹34.00 – ₹175.00 | ~22–26% |
| **Total** | **10 Active Supermarket Categories** | — | **180** | **`BIQ-001`–`BIQ-180`** | **₹15.00 – ₹699.00** | — |

- Every `BIQ-*` SKU has a unique `sku`, `slug`, `subcategory`, `brand` (`Deccan Harvest`, `BasketIQ Pantry`, `BasketIQ Select`, `CrunchCraft`, `OvenBaked`, `HaldiSpice`, `Sahyadri Dairy`, `Nilgiri Leaf`, `OrchardPure`, `PureSpring`, `QuickBite`, `PureHome`, `Veda Care`, `MorningBowl`, `FarmDirect`), `package_qty`, `package_unit`, `price`, `cost_price` (`SYNTHETIC_DEMO`), `dietary_tags`, and local `/images/products/<SKU>.svg`.
- Legacy seed products (`id` `1..30`, `LEG-001`..`LEG-030`) remain preserved in MySQL with `active = false`, `provenance = LEGACY_SEED`, and `cost_price = NULL` (`cost_price_source = UNAVAILABLE`) so historical orders and reviews never break.
