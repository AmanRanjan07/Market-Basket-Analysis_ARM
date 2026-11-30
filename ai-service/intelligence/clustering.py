"""
Unsupervised K-Means Customer Segmentation (Phase 5).
Fits preprocessing & centroids strictly on training customers, evaluates K=2..8
with Silhouette / Davies-Bouldin / Calinski-Harabasz / multi-seed ARI stability,
and serializes centroids as transparent JSON (zero pickle).
"""

import math
from typing import Any, Dict, List, Optional
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import (
    adjusted_rand_score,
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)
from sklearn.preprocessing import StandardScaler

from .config import IntelligenceConfig


def _prepare_feature_matrix(df: pd.DataFrame, capability: str):
    """
    Build clean numeric feature matrix excluding IDs, synthetic generator context labels,
    and zero-variance columns. Applies log1p to skewed count/recency/monetary variables.
    """
    if capability == "FULL_RFM":
        candidate_specs = [
            ("recency_days", True),
            ("total_orders", True),
            ("total_spend", True),
            ("avg_basket_size", False),
            ("repeat_purchase_ratio", False),
            ("category_diversity_entropy", False),
        ]
    else:
        candidate_specs = [
            ("total_orders", True),
            ("avg_basket_size", False),
            ("repeat_purchase_ratio", False),
            ("avg_interpurchase_days", False),
            ("category_diversity_entropy", False),
        ]

    active_specs: List[Dict[str, Any]] = []
    cols_data: List[np.ndarray] = []
    medians: Dict[str, float] = {}

    for col, use_log1p in candidate_specs:
        if col not in df.columns:
            continue
        raw = pd.to_numeric(df[col], errors="coerce")
        if raw.notna().sum() == 0:
            continue
        med = float(raw.median())
        filled = raw.fillna(med).to_numpy(dtype=float)
        if use_log1p:
            filled = np.log1p(np.maximum(0.0, filled))
        if float(np.std(filled)) <= 1e-12:
            # Drop zero-variance feature cleanly
            continue
        medians[col] = round(med, 6)
        active_specs.append({"feature": col, "log1p": use_log1p, "median_impute": round(med, 6)})
        cols_data.append(filled)

    if not cols_data:
        return np.empty((len(df), 0)), [], {}

    matrix = np.column_stack(cols_data)
    return matrix, active_specs, medians


def predict_nearest_centroid(
    feature_row_dict: Dict[str, Any],
    model_artifact: Dict[str, Any],
) -> int:
    """
    Pure NumPy nearest-centroid prediction matching fitted scikit-learn KMeans.predict()
    over persisted scaler parameters and JSON centroids (no pickle required).
    """
    specs = model_artifact["feature_specs"]
    mean_arr = np.asarray(model_artifact["scaler_mean"], dtype=float)
    scale_arr = np.asarray(model_artifact["scaler_scale"], dtype=float)
    centroids = np.asarray(model_artifact["centroids_scaled"], dtype=float)

    vec = []
    for spec in specs:
        fname = spec["feature"]
        val = feature_row_dict.get(fname)
        if val is None or (isinstance(val, float) and math.isnan(val)):
            val = spec["median_impute"]
        v = float(val)
        if spec["log1p"]:
            v = math.log1p(max(0.0, v))
        vec.append(v)

    x_arr = (np.asarray(vec, dtype=float) - mean_arr) / np.where(scale_arr == 0.0, 1.0, scale_arr)
    dists = np.linalg.norm(centroids - x_arr, axis=1)
    return int(np.argmin(dists))


def _assign_descriptive_cluster_names(cluster_stats: List[Dict[str, Any]], capability: str) -> Dict[int, str]:
    """
    Assign neutral, data-driven cluster labels strictly from observed relative cluster profiles.
    Guarantees distinct deterministic labels within the fitted clustering artifact.
    """
    if not cluster_stats:
        return {}
    names: Dict[int, str] = {}
    used = set()

    if capability == "FULL_RFM":
        f_vals = [c["mean_frequency"] for c in cluster_stats]
        m_vals = [c["mean_monetary"] or 0.0 for c in cluster_stats]
        r_vals = [c["mean_recency_days"] or 0.0 for c in cluster_stats]
        bs_vals = [c["mean_basket_size"] for c in cluster_stats]
        med_f = float(np.median(f_vals))
        med_m = float(np.median(m_vals))
        med_r = float(np.median(r_vals))
        med_bs = float(np.median(bs_vals))

        # Order highest monetary/frequency first so labels match actual hierarchy
        for cs in sorted(cluster_stats, key=lambda c: (-(c["mean_monetary"] or 0.0), -c["mean_frequency"], c["cluster_id"])):
            cid = cs["cluster_id"]
            mf = cs["mean_frequency"]
            mm = cs["mean_monetary"] or 0.0
            mr = cs["mean_recency_days"] or 0.0
            mbs = cs["mean_basket_size"]

            if mf >= med_f and mm >= med_m and mr <= med_r:
                candidate = "Frequent Active High-Spend Shoppers"
            elif mf >= med_f and mm >= med_m:
                candidate = "Established Multi-Order Shoppers"
            elif mr > med_r * 1.15 and mf <= med_f:
                candidate = "Lower-Frequency Older-Recency Shoppers"
            elif mbs >= med_bs and mf <= med_f:
                candidate = "Larger-Basket Occasional Shoppers"
            elif mr <= med_r and mf <= med_f:
                candidate = "Recently Active Moderate Shoppers"
            else:
                candidate = "Moderate-Frequency Regulars"

            final = candidate
            suffix = 2
            while final in used:
                final = f"{candidate} ({suffix})"
                suffix += 1
            used.add(final)
            names[cid] = final
    else:
        med_bs = float(np.median([c["mean_basket_size"] for c in cluster_stats]))
        med_rep = float(np.median([c["mean_repeat_purchase_ratio"] for c in cluster_stats]))
        for cs in sorted(cluster_stats, key=lambda c: (-c["mean_repeat_purchase_ratio"], -c["mean_basket_size"], c["cluster_id"])):
            cid = cs["cluster_id"]
            if cs["mean_repeat_purchase_ratio"] >= med_rep and cs["mean_basket_size"] >= med_bs:
                candidate = "High-Repeat Larger-Basket Behavioural Group"
            elif cs["mean_repeat_purchase_ratio"] >= med_rep:
                candidate = "Repeat-Oriented Moderate-Basket Group"
            elif cs["mean_basket_size"] >= med_bs:
                candidate = "Exploratory Larger-Basket Group"
            else:
                candidate = "Exploratory Smaller-Basket Group"
            final = candidate
            suffix = 2
            while final in used:
                final = f"{candidate} ({suffix})"
                suffix += 1
            used.add(final)
            names[cid] = final
    return names


def fit_kmeans_segmentation(
    profiles_payload: Dict[str, Any],
    items_df: pd.DataFrame,
    config: IntelligenceConfig,
) -> Dict[str, Any]:
    """
    Evaluate candidate K=2..8 on standardized training features, select defensible K,
    build detailed cluster summaries, and verify nearest-centroid reconstruction parity.
    """
    profiles = profiles_payload.get("profiles", [])
    capability = profiles_payload.get("rfm_capability", "PARTIAL_RF_BEHAVIOURAL")
    dataset_id = profiles_payload.get("dataset_id", config.dataset_id)

    df = pd.DataFrame(profiles)
    n_cust = len(df)
    if n_cust < 4:
        return {
            "dataset_id": dataset_id,
            "status": "INSUFFICIENT_CUSTOMERS",
            "eligible_customers": n_cust,
            "selected_k": None,
            "evaluations": [],
            "model_artifact": None,
            "assignments": [],
            "cluster_profiles": [],
            "reconstruction_parity_passed": True,
        }

    X_raw, feature_specs, medians = _prepare_feature_matrix(df, capability)
    if X_raw.shape[1] < 2:
        return {
            "dataset_id": dataset_id,
            "status": "INSUFFICIENT_VARIANCE",
            "eligible_customers": n_cust,
            "selected_k": None,
            "evaluations": [],
            "model_artifact": None,
            "assignments": [],
            "cluster_profiles": [],
            "reconstruction_parity_passed": True,
        }

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_raw)

    # Check unique feature vectors so K <= n_unique
    n_unique = int(len(np.unique(np.round(X_scaled, 8), axis=0)))
    k_upper = min(config.k_max, n_cust - 1, n_unique)
    k_lower = min(config.k_min, k_upper)
    if k_upper < 2:
        return {
            "dataset_id": dataset_id,
            "status": "INSUFFICIENT_DISTINCT_VECTORS",
            "eligible_customers": n_cust,
            "selected_k": None,
            "evaluations": [],
            "model_artifact": None,
            "assignments": [],
            "cluster_profiles": [],
            "reconstruction_parity_passed": True,
        }

    evaluations: List[Dict[str, Any]] = []
    fitted_models: Dict[int, KMeans] = {}
    min_viable_size = max(5, int(0.03 * n_cust)) if n_cust >= 100 else max(2, int(0.05 * n_cust))

    for k in range(k_lower, k_upper + 1):
        km = KMeans(n_clusters=k, random_state=config.random_state, n_init=config.kmeans_n_init)
        labels = km.fit_predict(X_scaled)
        fitted_models[k] = km

        sil = float(silhouette_score(X_scaled, labels))
        db = float(davies_bouldin_score(X_scaled, labels))
        ch = float(calinski_harabasz_score(X_scaled, labels))

        # Multi-seed stability check via Adjusted Rand Index
        aris = []
        for alt_seed in (7, 99):
            km_alt = KMeans(n_clusters=k, random_state=alt_seed, n_init=config.kmeans_n_init)
            labels_alt = km_alt.fit_predict(X_scaled)
            aris.append(float(adjusted_rand_score(labels, labels_alt)))

        unique_lbl, counts = np.unique(labels, return_counts=True)
        size_map = {int(u): int(c) for u, c in zip(unique_lbl, counts)}
        evaluations.append({
            "k": int(k),
            "inertia": round(float(km.inertia_), 4),
            "silhouette_score": round(sil, 6),
            "davies_bouldin_index": round(db, 6),
            "calinski_harabasz_score": round(ch, 4),
            "seed_stability_mean_ari": round(float(np.mean(aris)), 6),
            "cluster_sizes": size_map,
            "min_cluster_size": int(counts.min()),
            "meets_min_size_preference": bool(int(counts.min()) >= min_viable_size),
        })

    # Select best K: prefer candidates meeting min_cluster_size & high silhouette + stability
    viable = [e for e in evaluations if e["meets_min_size_preference"]]
    pool = viable if viable else evaluations
    # Prefer balanced K (>= 3 if available within narrow 0.03 silhouette of top K=2 binary split, else top silhouette)
    best_ev = max(pool, key=lambda e: (e["silhouette_score"], e["seed_stability_mean_ari"], -e["k"]))
    # Check whether K >= 3 offers clear multi-segment interpretability without severe silhouette degradation
    multi_pool = [e for e in pool if 3 <= e["k"] <= 5 and e["seed_stability_mean_ari"] >= 0.85]
    if best_ev["k"] == 2 and multi_pool:
        best_multi = max(multi_pool, key=lambda e: (e["silhouette_score"], e["seed_stability_mean_ari"]))
        if best_ev["silhouette_score"] - best_multi["silhouette_score"] <= 0.06:
            best_ev = best_multi

    selected_k = int(best_ev["k"])
    best_model = fitted_models[selected_k]
    raw_labels = best_model.predict(X_scaled)

    # Canonical cluster ID ordering: rank clusters deterministically by descending (mean_monetary or avg_basket_size, frequency)
    df["_raw_cluster"] = raw_labels
    order_col = "total_spend" if capability == "FULL_RFM" else "avg_basket_size"
    cluster_rank_order = (
        df.groupby("_raw_cluster")[[order_col, "total_orders"]]
        .mean()
        .sort_values([order_col, "total_orders"], ascending=[False, False])
        .index.tolist()
    )
    remap = {int(old): int(new) for new, old in enumerate(cluster_rank_order)}
    canonical_labels = np.array([remap[int(lbl)] for lbl in raw_labels], dtype=int)
    df["cluster_id"] = canonical_labels

    # Reorder centroids to match canonical cluster IDs 0..K-1
    inv_remap = {new: old for old, new in remap.items()}
    ordered_centroids = [best_model.cluster_centers_[inv_remap[i]].tolist() for i in range(selected_k)]

    model_artifact = {
        "algorithm": "KMeans",
        "dataset_id": dataset_id,
        "rfm_capability": capability,
        "selected_k": selected_k,
        "random_state": config.random_state,
        "n_init": config.kmeans_n_init,
        "scaler": "StandardScaler",
        "feature_specs": feature_specs,
        "scaler_mean": [round(float(x), 8) for x in scaler.mean_],
        "scaler_scale": [round(float(x), 8) for x in scaler.scale_],
        "centroids_scaled": [[round(float(v), 8) for v in c] for c in ordered_centroids],
    }

    # Verify JSON nearest-centroid reconstruction parity across all training profiles
    parity_matches = 0
    for idx, prof in enumerate(profiles):
        pred = predict_nearest_centroid(prof, model_artifact)
        if pred == int(canonical_labels[idx]):
            parity_matches += 1
    reconstruction_ok = (parity_matches == n_cust)

    # Compute rich cluster profiles from training data
    cust_to_cluster = dict(zip(df["canonical_customer_id"], df["cluster_id"]))
    items_with_cluster = items_df.copy()
    items_with_cluster["cluster_id"] = items_with_cluster["canonical_customer_id"].map(cust_to_cluster)

    cluster_stats: List[Dict[str, Any]] = []
    for cid in range(selected_k):
        cdf = df[df["cluster_id"] == cid]
        cnt = int(len(cdf))
        c_items = items_with_cluster[items_with_cluster["cluster_id"] == cid]

        top_cats = []
        if not c_items.empty:
            cat_hits = c_items.groupby(["category_slug", "category_name"])["canonical_transaction_id"].nunique().reset_index(name="tx_cnt")
            for _, cr in cat_hits.sort_values(["tx_cnt", "category_slug"], ascending=[False, True]).head(3).iterrows():
                top_cats.append({
                    "category_slug": str(cr["category_slug"]),
                    "category_name": str(cr["category_name"]),
                    "transaction_count": int(cr["tx_cnt"]),
                })

        period_dist: Dict[str, float] = {}
        if cdf["preferred_shopping_period"].notna().any():
            vc = cdf["preferred_shopping_period"].value_counts(normalize=True)
            period_dist = {str(k): round(float(v), 4) for k, v in vc.items()}

        cluster_stats.append({
            "cluster_id": cid,
            "customer_count": cnt,
            "customer_share": round(cnt / float(n_cust), 4),
            "mean_recency_days": round(float(cdf["recency_days"].mean()), 2) if cdf["recency_days"].notna().any() else None,
            "median_recency_days": round(float(cdf["recency_days"].median()), 2) if cdf["recency_days"].notna().any() else None,
            "mean_frequency": round(float(cdf["total_orders"].mean()), 2),
            "median_frequency": round(float(cdf["total_orders"].median()), 2),
            "mean_monetary": round(float(cdf["total_spend"].mean()), 2) if cdf["total_spend"].notna().any() else None,
            "median_monetary": round(float(cdf["total_spend"].median()), 2) if cdf["total_spend"].notna().any() else None,
            "mean_basket_size": round(float(cdf["avg_basket_size"].mean()), 2),
            "mean_order_value": round(float(cdf["avg_order_value"].mean()), 2) if cdf["avg_order_value"].notna().any() else None,
            "mean_repeat_purchase_ratio": round(float(cdf["repeat_purchase_ratio"].mean()), 4),
            "preferred_categories": top_cats,
            "shopping_period_distribution": period_dist,
        })

    cluster_names = _assign_descriptive_cluster_names(cluster_stats, capability)
    for cs in cluster_stats:
        cs["cluster_label"] = cluster_names[cs["cluster_id"]]
    model_artifact["cluster_labels"] = {str(k): v for k, v in cluster_names.items()}

    assignments = [
        {
            "canonical_customer_id": str(row["canonical_customer_id"]),
            "cluster_id": int(row["cluster_id"]),
            "cluster_label": cluster_names[int(row["cluster_id"])],
        }
        for _, row in df.iterrows()
    ]

    # Build clean clustering features table (excluding IDs & context labels)
    feature_cols = ["canonical_customer_id", "cluster_id"] + [s["feature"] for s in feature_specs]
    features_export_df = df[feature_cols].copy()

    return {
        "dataset_id": dataset_id,
        "status": "COMPLETED",
        "rfm_capability": capability,
        "eligible_customers": n_cust,
        "selected_k": selected_k,
        "selection_metrics": best_ev,
        "quality_caveat": (
            "Silhouette < 0.40 indicates moderate/overlapping retail cluster separation rather than sharply disjoint groups; retain alongside interpretable RFM."
            if best_ev["silhouette_score"] < 0.40
            else "Silhouette >= 0.40 indicates coherent unsupervised cluster structure."
        ),
        "evaluations": evaluations,
        "model_artifact": model_artifact,
        "cluster_profiles": cluster_stats,
        "assignments": assignments,
        "features_df": features_export_df,
        "reconstruction_parity_passed": reconstruction_ok,
    }
