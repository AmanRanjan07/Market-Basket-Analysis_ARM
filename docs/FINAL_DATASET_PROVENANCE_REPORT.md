# BasketIQ — Final Dataset Provenance Report (Phase 9)

**Project:** BasketIQ (*Smarter baskets. Better decisions.*)  
**Official Academic Title:** Market-Basket Analysis and Association-Rule Mining (KL University CSE-1, Batch 95, Use Case DSCI-07)

---

## 1. Multi-Dataset Research Scope & Disclosure

BasketIQ maintains strict separation between synthetic benchmark data, exploratory legacy benchmarks, and genuine external real-world retail datasets.

| Group | Local Dataset ID | Status | Scale & Attributes | Provenance Disclosure |
|---|---|---|---|---|
| **Dataset A** | `legacy_instacart` | Present (`data/raw/`) | 300 orders / 30 dense SKUs; 225 train / 75 held-out test (`0` singletons). | Relative order sequence only. Lacks calendar dates, timestamps, unit prices, and wholesale costs. Retained solely for structural rule/ranking cross-checks. |
| **Dataset B** | `uci_online_retail_ii` | **Integrated (`data/external/uci_online_retail_ii/`)** | Official **UCI Online Retail II** (`ID=502`, Daqing Chen, CC BY 4.0, DOI `10.24432/C5CG6D`): `1,067,371` raw workbook lines -> `39,516` clean UK/international invoices across `4,723` SKUs; `31,612` train / `7,904` held-out (`7,366` eligible multi-item); `5,852` ID'd customers (`5,183` train). | Genuine real-world transactions (`is_synthetic: false`). Native `GBP (£)` prices & naive UK business timestamps preserved; wholesale costs & categories `UNAVAILABLE` (Profitability omitted via BVS renormalization). |
| **Dataset C** | `basketiq_synthetic` | Present (`data/processed/basketiq_synthetic_clean/`) | 10,000 raw -> 9,525 clean orders (`475` cancelled/failed excluded); 7,620 train / 1,905 held-out test (1,761 eligible multi-item). | Deterministically synthesized (`is_synthetic: true`) Indian supermarket transactions aligned to 180 active BasketIQ SKUs, `Asia/Kolkata` timestamps, and `SYNTHETIC_DEMO` cost proxies. |

---

## 2. Raw Input Integrity Hashes
- `data/raw/orders.csv` SHA-256: `607FC18F318E2AC401A53C827EF4E4900FFD38C88E40D7BFE85217E0ED8B105B` (untouched across Phases 3–9.1).
- `data/raw/products.csv` SHA-256: `C80811086EE7328777CACC92427C0A1C200631925ECE3E0206690C966A9E0B8C` (untouched across Phases 3–9.1).
- `data/external/uci_online_retail_ii/raw/online_retail_ii.zip` SHA-256: `572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb`.
- `data/external/uci_online_retail_ii/raw/online_retail_II.xlsx` SHA-256: `bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`.

## 3. Strict Cross-Dataset Namespace & Storefront Isolation
- Product & customer namespaces (`instacart_legacy:*`, `uci_online_retail_ii:*`, `basketiq:*` / `basketiq_synthetic:*`) never intersect across cleaning, association mining, customer intelligence, or SQL storefront endpoints (`180` INR items remain strictly isolated).
