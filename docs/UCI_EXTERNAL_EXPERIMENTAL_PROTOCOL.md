# BasketIQ — External Real-World Experimental Protocol (UCI Online Retail II)

**Experiment ID:** `BASKETIQ-EXP-PHASE9-1-UCI-EXTERNAL`  
**Protocol Version:** `9.1.0`  
**Dataset:** Dataset B — Genuine UCI Online Retail II (`archive.ics.uci.edu/dataset/502`, DOI `10.24432/C5CG6D`, Licence `CC BY 4.0`)  
**Scope Notice:** This protocol was frozen **prior to evaluating any held-out test invoice targets**, strictly separate from Phase 6 sub-validation and Phase 9 frozen results on Dataset A (`legacy_instacart`) and Dataset C (`basketiq_synthetic`).

---

## 1. Chronological Splits & Zero-Leakage Boundary
- **Clean Invoices:** `39,516` valid distinct invoices across `2009-12-01T07:45:00` to `2011-12-09T12:50:00` (`GBP`).
- **Chronological Ordering:** Sorted deterministically by `(transaction_timestamp, canonical_transaction_id)`.
- **Train Split (80%):** First `31,612` invoices (`sub_train`: first `25,289` [64%]; `sub_val`: next `6,323` [16%]).
- **Held-Out Test Split (20%):** Final `7,904` invoices (`train_max_timestamp <= test_min_timestamp`, `0` overlapping invoice IDs).

## 2. Evaluation Eligibility & Guest Invoice Policy
- Invoices missing `Customer ID` (`2,922` invoices) remain eligible for non-personalized association mining and evaluation, with Customer Relevance (`R`) transparently set to `UNAVAILABLE` and convex weights renormalized proportionally over `[A, S, N, T]`.
- Unidentified guest invoices are strictly excluded from customer-identity-dependent RFM segmentation and K-Means clustering (`5,852` identified clean customers total).
- Singleton baskets (`item_count = 1`) are excluded from held-out masked-item completion denominators (`eligible_held_out_min_distinct_skus = 2`).
- Deterministic cyclic holdout masking (`held_idx = eval_idx % len(sorted_distinct_skus)`).

## 3. Mining Thresholds & Resource Bounds
- Genuine FP-Growth (`mlxtend`) and independent vertical TID-Set ECLAT executed identically on the `31,612` training invoices at:
  - Primary thresholds: **`min_support = 0.02`** (`267` frequent singletons) and **`min_support = 0.015`** (`415` frequent singletons), `min_confidence = 0.20`, `min_lift = 1.0`, `max_itemset_length = 3`.
  - Sensitivity thresholds: `[0.05, 0.03, 0.02, 0.015]`.
- Exact frequent-itemset count & support parity verified between FP-Growth and ECLAT.

## 4. Enhanced MBA Component & Currency Integrity Policy
- **Profitability (`P`):** Marked **`UNAVAILABLE`** (UCI contains GBP unit sale prices only and zero genuine wholesale cost prices; never synthesized or relabelled as INR).
- **Category Affinity:** Marked **`UNAVAILABLE`** (UCI has no category taxonomy; Customer Relevance `R` uses training product penetration + RFM segment affinity + frequency/recency).
- **Timezone:** UK local timestamps (`Europe/London` business periods `EARLY_MORNING`, `MORNING`, `AFTERNOON`, `EVENING`, `NIGHT`; never `Asia/Kolkata`).
- **Active Variants Evaluated:** `popularity_baseline`, `traditional_0.02`, `enhanced_balanced_0.02`, `association_plus_stability_0.02`, `traditional_0.015`, `enhanced_balanced_0.015`, `enhanced_relevance_0.015`, `enhanced_discovery_0.015`, `association_plus_stability_0.015` (weight profile `business_oriented` omitted as cost-free margin interpretation does not apply).

## 5. Statistical Uncertainty Protocol
- **Customer-Cluster Paired Bootstrap:** `B = 2,000` replicates, deterministic `seed = 20261126`, clustered by `canonical_customer_id` (falling back to invoice ID cluster for guest invoices).
- **Metrics Reported:** `Precision@{3,5,10}`, `Recall@{3,5,10}`, `HitRate@{3,5,10}`, `NDCG@{3,5,10}`, `MRR`, Recommendation Availability Rate, SKU Catalogue Coverage, Mean Novelty, Mean Stability, Customer Relevance, Temporal Relevance, and 95% CIs + paired p-values.
