# Phase 9.1 — Real-World Retail Dataset Validation & External Benchmark Implementation

## 1. Objective & Scope
Phase 9.1 resolves BasketIQ's primary external-validity limitation from Phases 3–9 by integrating the genuine, publicly benchmarked **UCI Online Retail II** transaction dataset (`ID=502`) as **Dataset B** (`uci_online_retail_ii`), cleanly isolated alongside **Dataset A** (`legacy_instacart`) and **Dataset C** (`basketiq_synthetic`).

## 2. Dataset Architecture & Strict Namespace Isolation
- **Dataset A (`legacy_instacart`):** `300` clean synthetic/exploratory records across `30` SKUs (`LEGACY SYNTHETIC DATASET`; no prices, no calendar dates).
- **Dataset B (`uci_online_retail_ii`):** `1,067,371` raw UK non-store retail workbook lines -> `39,516` clean invoices across `4,723` SKUs (`REAL-WORLD PUBLIC DATASET`; genuine `GBP (£)` prices, naive UK business timestamps, zero synthetic cost margins, zero invented categories).
- **Dataset C (`basketiq_synthetic`):** `9,525` clean simulated orders across `180` Indian SKUs (`SYNTHETIC DEMONSTRATION DATASET`; seeded INR prices, seeded proxy margins, Asia/Kolkata synthetic dates).

Every identifier in Dataset B uses strict `uci_online_retail_ii:` prefixes (`canonical_transaction_id`, `canonical_product_id`, `canonical_customer_id`), preserving complete isolation from SQL storefront catalogue (`180` INR items) and synthetic/legacy analytical artifacts.

## 3. Codebase Integration Summary
- **Acquisition:** `scripts/acquire_uci_online_retail_ii.py` downloads, SHA-256 hashes, extracts, and records official UCI metadata into `data/external/uci_online_retail_ii/`.
- **Data Engineering (`ai-service/external_eval/`):**
  - `xlsx_reader.py`: Zero-dependency O(1)-memory Python stdlib OOXML streaming parser (`zipfile` + `xml.etree.ElementTree`) decoding Excel 1900 serial timestamps cleanly.
  - `preprocessing.py`: Streams both Excel sheets (`1,067,371` lines), reconciles every excluded row (`C`-cancellations, non-positive qty/price, non-merchandise StockCodes, exact duplicates), aggregates repeated `(Invoice, StockCode)` lines, preserves guest invoices without Customer ID for basket mining while excluding them from RFM, and builds deterministic chronological `80/20` splits.
  - `protocol.py`: Runs pre-test leakage audit (`0` overlap) and freezes configuration hash `5d7161c3aa3d0f62bc20bc04f9e6ae764b6af36fe63a0339c752651ad8a2ef0d` before test access.
  - `mining_and_intelligence.py`: Runs identical Phase 4 (`FP-Growth` & `ECLAT` @ `0.02` & `0.015`) and Phase 5 (`FULL_RFM`, `K-Means K=3`, UK `Europe/London` temporal analytics) exclusively on `31,612` training invoices.
  - `evaluator.py` & `cross_dataset.py`: Runs single-shot held-out leave-one-out ranking across `7,366` eligible test baskets (`Profitability = UNAVAILABLE`, renormalized `[A, R, S, N, T]`), `B=2,000` customer-cluster bootstrap (`3,317` clusters), and unpooled Tri-Dataset Comparison A vs B vs C.
- **Backend & Dashboard (`research_eval/service.py`, `AdminAnalyticsController.java`, `frontend/src/components/analytics/`):**
  - Exposes `uci_online_retail_ii` across all analytics tabs, `bvs-lab/simulate` (explicit `Profitability = UNAVAILABLE` weight renormalization), `cross_dataset_csv` export, Research Evaluation held-out comparison, and updated Faculty Presentation slides.
