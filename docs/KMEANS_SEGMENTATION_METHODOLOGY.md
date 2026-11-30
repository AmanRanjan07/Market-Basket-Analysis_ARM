# BasketIQ — K-Means Customer Segmentation Methodology (`clustering.py`)

**Module:** `ai-service/intelligence/clustering.py` (`fit_kmeans_segmentation`, `predict_nearest_centroid`)  
**Library:** `scikit-learn==1.9.1` (`StandardScaler`, `KMeans`, `silhouette_score`, `davies_bouldin_score`, `calinski_harabasz_score`, `adjusted_rand_score`)

---

## 1. Feature Engineering & Leakage Controls

- **Excluded Inputs:** Customer IDs, synthetic generator context labels, and post-cutoff test orders are never passed to clustering.
- **Full-RFM Feature Vector (`basketiq_synthetic`):** `log1p(recency_days)`, `log1p(total_orders)`, `log1p(total_spend)`, `avg_basket_size`, `repeat_purchase_ratio`, `category_diversity_entropy` (skewed count/spend/recency variables compressed with `log1p`; zero-variance features automatically dropped).
- **Partial-RF Feature Vector (`legacy_instacart`):** `log1p(total_orders)`, `avg_basket_size`, `repeat_purchase_ratio`, `avg_interpurchase_days`, `category_diversity_entropy` (`total_orders` automatically dropped as zero-variance since all 75 users have exactly `3` training orders!).
- **Scaling:** `StandardScaler` fit strictly on the training customer matrix.
- **Zero-Pickle Deployment Parity:** Scaler `mean_`, `scale_`, feature specs, and canonical cluster centroids are persisted in JSON (`clustering_model.json`). Pure-NumPy `predict_nearest_centroid(...)` achieved **100% (`954/954` and `75/75`)** identical cluster assignment parity against `sklearn.KMeans`.
