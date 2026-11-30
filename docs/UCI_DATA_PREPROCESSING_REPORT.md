# UCI Online Retail II — Deterministic Data Preprocessing & Accounting Report

## 1. Ingestion & Timestamp Decoding
Because `openpyxl` is absent in the frozen Python environment, `ai-service/external_eval/xlsx_reader.py` streams `xl/sharedStrings.xml` and worksheet XMLs directly via Python stdlib `zipfile` and `xml.etree.ElementTree` (`root.clear()` O(1)-memory release), converting IEEE-754 1900 Excel serial dates (`1899-12-30` epoch, `date1904=false`) rounded cleanly to nearest second in UK local retail time (`Europe/London`). Runtime: `142.022 s`.

## 2. Row-by-Row Accounting & Reconciliation Ledger
Every single raw record across both worksheets reconciles strictly to zero discrepancy:

| Stage / Disposition | Count | Reconciliation Formula |
|---|---:|---|
| Raw lines (`Year 2009-2010`) | `525,461` | Sheet 1 |
| Raw lines (`Year 2010-2011`) | `541,910` | Sheet 2 |
| **Total Raw Data Lines** | **`1,067,371`** | `525,461 + 541,910` |
| Excluded: `C`-prefix cancelled rows (`8,292` invoices) | `19,494` | Returned / credit cancellations |
| Excluded: Non-positive quantity (non-cancel) | `3,457` | Damaged / write-off qty `<= 0` |
| Excluded: Non-positive price (`<= £0.00`) | `2,750` | Free/promotional/adjustment zero price |
| Excluded: Non-merchandise administrative StockCodes | `4,668` | `POST`, `DOT`, `M`, `BANK CHARGES`, `D`, `CRUK`, `ADJUST*`, `C2`, `AMAZONFEE`, `B`, `S`, `PADS`, `TEST*`, `SP1002`, `GIFT*` |
| Excluded: Exact row duplicates removed | `33,664` | Identical `(Invoice, StockCode, Description, Qty, Timestamp, Price, Customer ID, Country)` |
| **Valid Non-Duplicate Rows Retained** | **`1,003,338`** | `1,067,371 - (19,494 + 3,457 + 2,750 + 4,668 + 33,664)` |
| Repeated legitimate `(Invoice, StockCode)` lines merged | `11,304` | Quantities summed within invoice-SKU (`1,003,338 - 11,304`) |
| **Final Clean Unique `(Invoice, StockCode)` Lines** | **`992,034`** | Basket-ready clean lines (`39,516` clean invoices) |

## 3. Attribute Handling & Honest Feature Policies
- **Description Multiplicity:** `596` SKUs appeared with multiple raw spelling variations in `online_retail_II.xlsx`; resolved deterministically by modal clean non-empty description per `StockCode`. Raw rows with missing/`?` description (`4,474`) either matched their SKU modal description or fell back cleanly if non-excluded.
- **Missing Customer IDs (`243,007` raw rows -> `2,922` clean invoices / `225,955` clean lines):** Retained for invoice-level Association Rule Mining (`FP-Growth`/`ECLAT`) and marked guest (`Relevance R = UNAVAILABLE` during evaluation), while strictly excluded from identified customer RFM (`5,852` unique identified customers overall; `5,183` in training).
- **No Fake Enrichments:** Original `GBP (£)` prices preserved verbatim (`cost_price = NaN`, `cost_price_source = UNAVAILABLE`, zero synthetic Indian taxonomy mapping).

## 4. Strict Chronological Split Integrity
- **Train Split (`80%`, `31,612` invoices):** `2009-12-01T07:45:00` to `2011-08-19T11:46:00`
  - Sub-Train (`25,289`) & Sub-Validation (`6,323`) nested strictly within train
  - `training_split_hash`: `7749384dfcc299b4f7b7de575f9e36820f2c40a4039faf4589d2aa3a1267d5c6`
- **Held-Out Test Split (`20%`, `7,904` invoices):** `2011-08-19T11:47:00` to `2011-12-09T12:50:00`
  - `test_split_hash`: `7707d61ac4e68f3942229a49d4e087e51e2f3163c01c76eaa1a8377e96125856`
- **Overlap (`Train ∩ Test`):** `0` invoices (`cleaned_transactions.csv` SHA-256: `10e216bb58c074a48ebc25dbdd38866bc2525e1ad2dc0ffd1abcb30a88eaacd0`).
