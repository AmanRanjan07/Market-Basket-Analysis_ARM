# UCI Online Retail II — Data Quality, Distribution & Schema Profile

## 1. Clean Corpus Summary
- **Clean Invoices:** `39,516` (`36,594` identified customer invoices across `5,852` customers; `2,922` guest invoices missing Customer ID)
- **Clean Unique `(Invoice, StockCode)` Lines:** `992,034` (`225,955` lines in guest invoices)
- **Unique Clean SKUs:** `4,723`
- **Calendar Time Span:** `2009-12-01T07:45:00` to `2011-12-09T12:50:00` (24+ months naive UK retailer timestamps)

## 2. Basket Size Distribution (Distinct Clean SKUs per Invoice)
- **Total Clean Invoices:** `39,516`
- **Single-Item (Singleton) Baskets:** `3,208` (`8.12%` — retained in frequency support denominators, cleanly excluded from held-out multi-item target prediction denominator)
- **Multi-Item Baskets (`>= 2` items):** `36,308` (`91.88%`)
- **Min / Median / Mean / P95 / Max Basket Size:** `1` / `15.0` / `25.1046` / `73.0` / `1,106` items

Notice the fundamental structural shift vs BasketIQ Synthetic (`mean = 5.04`, `180` SKUs): UCI contains ~`26.2×` more SKUs (`4,723` vs `180`) and ~`5×` larger wholesale/gift baskets (`mean = 25.10`).

## 3. Geographic Distribution (Top Clean Invoices by Country)
| Country | Clean Invoices | Share (%) |
|---|---:|---:|
| United Kingdom | `36,184` | `91.57%` |
| Germany | `753` | `1.91%` |
| France | `598` | `1.51%` |
| EIRE | `581` | `1.47%` |
| Netherlands | `216` | `0.55%` |
| Spain | `144` | `0.36%` |
| Belgium | `143` | `0.36%` |
| Other Countries (Sweden, Australia, Portugal, Switzerland, etc.) | `897` | `2.27%` |

## 4. Schema Honesty & Missing Attributes
- Wholesale unit costs: **Not present (`UNAVAILABLE`)**.
- Item category hierarchy: **Not present (`Uncategorized`)**.
- Delivery fees / margins: **Not present (`POST`/`DOT` excluded during cleaning)**.
