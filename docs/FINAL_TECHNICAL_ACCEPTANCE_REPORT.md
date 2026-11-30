# BasketIQ — Final Technical Acceptance Report (Phase 14.6)

**Institution:** KL University | **Department:** CSE-1 | **Batch:** 95 | **Use-Case ID:** DSCI-07  
**Date:** 2026-11-28

---

## 1. Automated Test & Build Results

| Check | Command | Result |
| :--- | :--- | :--- |
| **Python Regression Suite** | `.\ai-service\.venv\Scripts\python.exe -m pytest -q ai-service/tests` | **105 passed, 0 failed** (`35.76s`) |
| **Java Backend Suite** | `mvn test -q` | **73 passed, 0 failed** (exit code `0`) |
| **Frontend Production Build** | `npm run build` | **1,606 modules** built cleanly (`17.51s`) |
| **Offline Demo Package** | `.\ai-service\.venv\Scripts\python.exe .\scripts\prepare_offline_demo.py` | **28/28 snapshots + manifest** (`0` external CDN refs) |
| **Credential Leakage Scan** | `Select-String` across `frontend/src` & `application*.yml` | **0 matches** |

---

## 2. Frozen Baseline Artifact SHA-256 Integrity

All 5 frozen research & dataset artifacts remain bit-for-bit identical:
- `data/artifacts/phase9/frozen_experimental_protocol.json`: `96F99E150ABBB546079B4F83F429A8F270F67B17868AF8FB1DAE62FC8B5A70B1`
- `data/artifacts/phase9/uci_online_retail_ii/frozen_experimental_protocol.json`: `CB9FFAC5DC1562438CA0E77F881894702691C8386809EB6062E768279874E618`
- `data/external/uci_online_retail_ii/raw/online_retail_II.xlsx`: `BCBE73B35F5B7BABF197FB0CB983A11F5D9FF929078D4AA53D171B1F2DF2E980`
- `data/processed/basketiq_synthetic/orders.csv`: `AB67D3FF811FA29FF3FB1E2F4B67B2423D1329120DC982592EC03172EDAAFDE0`
- `data/processed/basketiq_synthetic/products.csv`: `12BDBB117CFACABE0DCA264AB68E879E5A7F61E02257A9C4254B0CE1964B6C36`

---

## 3. Live Browser & Projector Verification

- **Faculty Presentation Mode (`1920×1080` & `1366×768`):** All 15 slides (`Slide 1 / 15` through `Slide 15 / 15`), `Fullscreen` control, live/snapshot provenance indicator, and guided Slide 11 jump (`Open BVS Simulator Lab`) verified with zero clipping or console errors.
- **Storefront & Catalogue (`1920×1080` & `390×844` mobile):** HomePage (`31/31` images) and Catalogue (`24/24` `.webp` images) rendered cleanly with HTTP `200` on all `.webp` requests and zero horizontal overflow on mobile.
- **Interactive MBA Lab (Phase 14.2), BVS Lab (Phase 14.3), & Payment-Free Demo Basket (Phase 14.4):** All verified end-to-end in live browser sessions.

---

## 4. Explicit Scope & Persistence Disclosures

- **Local Persistence:** Verified on local H2 (`start_basketiq_local.ps1`) and H2 `test` profile; real MySQL `basketiq_dev` persistence remains **owner-credential-deferred** (`MYSQL94` on port `3306`).
- **Shopping Assistant:** Deterministic local/offline mode verified (`23/23` checks); live Gemini API is optional and not required for faculty evaluation.
- **Payment Gateways:** Production Razorpay checkout/webhook code remains untouched and isolated; storefront evaluation uses the dedicated payment-free `DEMO-TX` simulation pathway.
