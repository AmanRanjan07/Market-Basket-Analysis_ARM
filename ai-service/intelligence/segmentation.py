"""
Cross-Tabulation Comparison Between Interpretable RFM Segments & K-Means Clusters.
Evaluates agreement transparently without treating RFM as supervised ground truth.
"""

from typing import Any, Dict, List
import pandas as pd
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score


def compare_rfm_and_kmeans(
    rfm_payload: Dict[str, Any],
    clustering_payload: Dict[str, Any],
) -> Dict[str, Any]:
    rfm_records = rfm_payload.get("rfm_records", [])
    cluster_assignments = clustering_payload.get("assignments", [])

    if not rfm_records or not cluster_assignments or clustering_payload.get("selected_k") is None:
        return {
            "eligible_customers": len(rfm_records),
            "rfm_segment_count": len(rfm_payload.get("segment_summary", [])),
            "kmeans_cluster_count": 0,
            "comparison_available": False,
            "cross_tabulation": {},
            "adjusted_rand_index": None,
            "normalized_mutual_info": None,
        }

    rfm_df = pd.DataFrame(rfm_records)[["canonical_customer_id", "rfm_segment"]]
    cl_df = pd.DataFrame(cluster_assignments)[["canonical_customer_id", "cluster_id", "cluster_label"]]
    merged = rfm_df.merge(cl_df, on="canonical_customer_id", how="inner")

    ct = pd.crosstab(merged["rfm_segment"], merged["cluster_label"])
    ct_dict = {
        str(seg): {str(cl): int(ct.loc[seg, cl]) for cl in ct.columns}
        for seg in ct.index
    }

    ari = round(float(adjusted_rand_score(merged["rfm_segment"], merged["cluster_id"])), 6)
    nmi = round(float(normalized_mutual_info_score(merged["rfm_segment"], merged["cluster_id"])), 6)

    return {
        "eligible_customers": int(len(merged)),
        "rfm_segment_count": int(merged["rfm_segment"].nunique()),
        "kmeans_cluster_count": int(merged["cluster_id"].nunique()),
        "comparison_available": True,
        "adjusted_rand_index": ari,
        "normalized_mutual_info": nmi,
        "note": "RFM segments are rule-based quintiles, not supervised ground truth; ARI/NMI measure structural correspondence only.",
        "cross_tabulation": ct_dict,
    }
