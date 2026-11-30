# UCI Online Retail II — Pre-Test Data Leakage Audit Report

## 1. Verification Status & Timestamps
- **Audit Status:** **`PASSED`**
- **Experiment ID:** `BASKETIQ-EXP-PHASE9-1-UCI-EXTERNAL`
- **Dataset ID:** `uci_online_retail_ii`
- **Source Artifact:** `data/artifacts/phase9/uci_online_retail_ii/uci_data_leakage_audit.json`

## 2. Cryptographic & Temporal Partition Checks
| Audit Criterion | Observed Value | Requirement | Result |
|---|---:|---:|---|
| Training Invoice Count (`80%`) | `31,612` | Chronological prefix | **PASS** |
| Sub-Train (`64%`) / Sub-Val (`16%`) Count | `25,289` / `6,323` | Strictly inside Train | **PASS** |
| Held-Out Test Invoice Count (`20%`) | `7,904` | Chronological suffix | **PASS** |
| Overlap `Train ∩ Test` Invoices | `0` | Must equal `0` | **PASS** |
| Overlap `Sub-Train ∩ Sub-Val` Invoices | `0` | Must equal `0` | **PASS** |
| Maximum Training Timestamp | `2011-08-19T11:46:00` | Strictly `<= Test Min` | **PASS** |
| Minimum Held-Out Test Timestamp | `2011-08-19T11:47:00` | No future leakage | **PASS** |

## 3. Feature & Artifact Isolation Verification
1. **FP-Growth & ECLAT Rules:** Mined exclusively on the `31,612` training invoices.
2. **Temporal Stability (S):** Computed purely via training halves (`25,289` sub-train vs `6,323` sub-val / earlier vs later training windows).
3. **Customer RFM & K-Means (`5,183` users):** Computed strictly on training invoices prior to `2011-08-19T11:46:00`; held-out repeat shoppers only look up prior training profiles (cold-start test customers receive `Relevance = UNAVAILABLE`).
4. **Hashes Verified:**
   - `raw_workbook_sha256`: `bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`
   - `cleaned_transactions_sha256`: `10e216bb58c074a48ebc25dbdd38866bc2525e1ad2dc0ffd1abcb30a88eaacd0`
   - `training_split_hash`: `7749384dfcc299b4f7b7de575f9e36820f2c40a4039faf4589d2aa3a1267d5c6`
   - `test_split_hash`: `7707d61ac4e68f3942229a49d4e087e51e2f3163c01c76eaa1a8377e96125856`
   - `frozen_configuration_hash`: `5d7161c3aa3d0f62bc20bc04f9e6ae764b6af36fe63a0339c752651ad8a2ef0d`
