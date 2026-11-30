# BasketIQ — RFM Methodology & Validation (`rfm.py`)

**Modules:** `ai-service/intelligence/rfm.py`, `ai-service/intelligence/validation.py`  

---

## 1. Mathematical Definitions (`FULL_RFM`)

- **Reference Cutoff Timestamp:** Derived strictly from training partition cutoff (`2026-08-22T11:10:49+00:00` for `basketiq_synthetic`), never current wall-clock time.
- **Recency ($R$):** Elapsed days `(cutoff - latest_eligible_order_timestamp) / 86400.0` (lower $R \implies$ higher score `5`).
- **Frequency ($F$):** Count of distinct eligible completed `canonical_transaction_id` values (higher $F \implies$ higher score `5`).
- **Monetary ($M$):** $\sum (\text{quantity} \times \text{unit\_price})$ excluding `CANCELLED`, `PAYMENT_FAILED`, and held-out future transactions (higher $M \implies$ higher score `5`).
- **Tied / Small-Population Scoring (`_score_by_percentile`):** Uses deterministic average-rank percentile binning (`1..5`) fitted solely on training customers, storing empirical quantile boundaries in `rfm_scoring_boundaries.json` and guarding zero-variance features (default score `3`).

---

## 2. Dataset Capability Distinction

- **`basketiq_synthetic`:** `FULL_RFM` (Recency + Frequency + Monetary available).
- **`legacy_instacart`:** `PARTIAL_RF_BEHAVIOURAL` (`unit_price` and calendar dates absent -> `monetary = None`, `recency_days = None`; non-fabricated `Behavioural Low-History (Partial RF)` applied cleanly).

---

## 3. Hand-Calculated Validation Fixture (`validate_rfm_fixture`)

Reference timestamp `2026-01-31T10:00:00+05:30`; Customer A completed `2026-01-01` (`₹200`), `2026-01-15` (`₹350`), `2026-01-25` (`₹450`), plus 1 `CANCELLED` (`₹999`) and 1 post-cutoff `2026-02-05` (`₹888`) excluded cleanly:
- **Recency:** `6.0` days
- **Frequency:** `3`
- **Monetary:** `₹1,000.00`
- **Average Order Value:** `₹333.33` (`1000 / 3`)
- All assertions passed in `ai-service/tests/test_phase5_intelligence.py`.
