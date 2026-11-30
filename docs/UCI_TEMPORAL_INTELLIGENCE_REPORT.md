# UCI Online Retail II — UK Business Temporal Purchase Intelligence Report

## 1. Timezone & Calendar Integrity Policy
All `InvoiceDate` values from `online_retail_II.xlsx` represent **UK local retailer business timestamps (`Europe/London`)** spanning **`2009-12-01` to `2011-12-09`** (`2009-12` to `2011-08` strictly inside the `31,612` training invoices). Timestamps are NEVER converted into synthetic Indian IST periods.

## 2. Shopping Period Distribution (UK Business Hours)
| Shopping Period | UK Window | Train Invoices | Share |
|---|---|---:|---:|
| `EARLY_MORNING` | `00:00–05:59` | `0` | `0.00%` |
| `MORNING` | `06:00–11:59` | `10,568` | `33.43%` |
| **`AFTERNOON`** | `12:00–16:59` | **`19,187`** | **`60.70%`** |
| `EVENING` | `17:00–20:59` | `1,857` | `5.87%` |
| `NIGHT` | `21:00–23:59` | `0` | `0.00%` |

- **Peak Hours:** `12:00` (`5,038`, `15.94%`), `13:00` (`4,504`, `14.25%`), `14:00` (`3,972`, `12.56%`), and `11:00` (`3,922`, `12.41%`).
- **Daylight Business Concentration:** `94.13%` of all UK invoices occur strictly between `06:00` and `16:59`, zero orders occur between `21:00` and `05:59`.

## 3. Weekday vs Weekend & Seasonal Wholesale Rhythm
- **Weekday vs Weekend:** **`87.69%` weekday** (`27,719` invoices — peaking Thursday `20.71%` [`6,546`], Tuesday `18.27%`, Wednesday `17.98%`) vs **`12.31%` weekend** (`3,893` invoices — almost exclusively Sunday `12.22%`, with Saturday `0.09%` [`30` orders]).
- **Monthly Seasonal Demand:** Peak training volume occurred in **`2010-10` (`2,244` orders, AOV `£487.71`)** and **`2010-11` (`2,719` orders, AOV `£525.82`)** ahead of UK holiday wholesale restocking, while January (`2010-01` mean `£583.70`, `2011-01` mean `£620.15`) and August 2011 (`£589.42`) show larger bulk wholesale AOVs.
- **Cross-Domain Insight:** Whereas BasketIQ Synthetic models consumer evening supermarket browsing (`36%+` evening), genuine UCI B2B/gift retail runs strictly on UK daytime weekday office hours (`08:00–17:00`).
