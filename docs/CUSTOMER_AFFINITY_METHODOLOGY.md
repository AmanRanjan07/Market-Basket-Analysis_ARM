# BasketIQ — Customer Product, Category & Segment Affinity Methodology (`affinity.py`)

**Module:** `ai-service/intelligence/affinity.py` (`compute_customer_and_segment_affinities`)  

---

## 1. Product Affinity (`customer_product_affinity.json`)

For customer $u$ and product $i$ across training orders (`total_orders(u)`):
- **Raw Order Frequency:** $\text{freq}(u, i) = \frac{\text{orders}(u, i)}{\text{total\_orders}(u)}$
- **Recency Decay Weight:** When calendar timestamps exist (`training_cutoff` reference):
  $$w_{\text{recency}}(u, i) = \exp\!\left(-\frac{\ln 2}{60} \cdot \text{age\_days}\right)$$
  (When source data lacks calendar dates, e.g. `legacy_instacart`, $w_{\text{recency}} = 1.0$ neutrally.)
- **Decayed Product Affinity:** $\text{freq}(u, i) \cdot w_{\text{recency}}(u, i) \in (0, 1]$. Zero prior orders of product $i$ mean absent historical observation—never treated as negative dislike.

---

## 2. Category Affinity (`customer_category_affinity.json`)

- **Anti-Inflation Basket Penetration:** Each category $c$ is counted **at most once per distinct transaction ID** via `.groupby(["canonical_customer_id", "category_slug"])["canonical_transaction_id"].nunique()`, so buying 3 dairy items in 1 basket yields `1 / total_orders`, never `> 1.0`.
- Also records `quantity_share` and `spend_share` (`cat_spend / total_spend` where monetary prices exist).

---

## 3. Segment & Cluster Preferences (`segment_product_affinity.json`)

- Computed per RFM segment and per K-Means cluster strictly on training baskets.
- Applies `min_segment_customers >= 10` safeguard: segments smaller than `10` customers set `evidence_sufficient = false` and fall back deterministically to `GLOBAL_TRAINING_POPULARITY` instead of publishing noisy small-group rankings.
