# UCI Online Retail II — Official Provenance & Checksum Ledger

## 1. Official Source Verification
- **Dataset Title:** `Online Retail II`
- **Repository ID:** `502`
- **Creator:** `Daqing Chen`
- **DOI:** `10.24432/C5CG6D`
- **Landing URL:** `https://archive.ics.uci.edu/dataset/502/online+retail+ii`
- **Direct Archive URL:** `https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip`
- **Licence:** `Creative Commons Attribution 4.0 International` (`CC BY 4.0`)

## 2. Raw File Integrity Verification (`data/external/uci_online_retail_ii/raw/`)
| Artifact | Byte Size | SHA-256 Digest |
|---|---|---|
| `online_retail_ii.zip` | `45,622,418` bytes | `572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb` |
| `online_retail_II.xlsx` | `45,622,278` bytes | `bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980` |

## 3. Native Workbook Structure
- **Format:** OOXML Excel workbook (`.xlsx`), 1900 date epoch (`date1904 = false`)
- **Worksheet 1 (`Year 2009-2010`):** `525,461` data rows
- **Worksheet 2 (`Year 2010-2011`):** `541,910` data rows
- **Total Raw Data Lines:** `1,067,371`
- **Columns Preserved Verbatim:** `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`, `Country`

## 4. Non-Alteration & Storage Policy
Raw workbook bytes remain untouched inside `data/external/uci_online_retail_ii/raw/`. All derived cleaned tables (`data/processed/uci_online_retail_ii_clean/`) carry explicit `dataset_id = uci_online_retail_ii`, `currency = GBP`, and `is_synthetic = false`.
