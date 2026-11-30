"""
Mathematically Exact RFM Customer Analysis, Fitted Quantile Boundaries & Interpretable Segmentation.
Supports full RFM (Dataset C/D) and explicit partial RF / behavioural handling (Dataset A).
"""

from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from .config import IntelligenceConfig


def _fit_quantile_edges(values: pd.Series, bins: int = 5) -> List[float]:
    clean = pd.to_numeric(values, errors="coerce").dropna().sort_values()
    if clean.empty or clean.nunique() <= 1:
        val = float(clean.iloc[0]) if not clean.empty else 0.0
        return [val, val]
    qs = np.linspace(0.0, 1.0, bins + 1)
    edges = np.quantile(clean.to_numpy(dtype=float), qs)
    # Deduplicate non-strictly-increasing edges deterministically
    unique_edges = [float(edges[0])]
    for e in edges[1:]:
        if float(e) > unique_edges[-1] + 1e-12:
            unique_edges.append(float(e))
    if len(unique_edges) == 1:
        unique_edges.append(unique_edges[0])
    return unique_edges


def _score_by_percentile(values: pd.Series, higher_is_better: bool) -> Tuple[pd.Series, List[float]]:
    """
    Deterministic rank-percentile 1..5 scoring immune to heavy ties / small populations / zero variance.
    Also records empirical quintile edges for inspection and artifact transparency.
    """
    clean = pd.to_numeric(values, errors="coerce")
    edges = _fit_quantile_edges(clean, bins=5)
    if clean.dropna().nunique() <= 1:
        return pd.Series([3 if pd.notna(v) else None for v in clean], index=clean.index, dtype="object"), edges

    # Rank average tie-breaking in (0, 1] scaled deterministically to 1..5
    pct = clean.rank(method="average", pct=True)
    if not higher_is_better:
        # Lower numeric value (recency) receives higher score 5
        raw_score = np.ceil((1.0 - pct + 1e-12) * 5.0).clip(1, 5)
    else:
        raw_score = np.ceil((pct - 1e-12) * 5.0).clip(1, 5)

    out = [int(s) if pd.notna(s) else None for s in raw_score]
    return pd.Series(out, index=clean.index, dtype="object"), edges


def _classify_rfm_segment(r: Optional[int], f: Optional[int], m: Optional[int], total_orders: int, capability: str) -> str:
    """
    Explicit, non-overlapping interpretable segment classification rules:
      - Full RFM: R, F, M in 1..5
      - Partial RF: explicit label marking missing monetary/calendar recency
    """
    if total_orders <= 0:
        return "Insufficient History"
    if capability != "FULL_RFM" or r is None or f is None or m is None:
        if total_orders >= 4:
            return "Behavioural Repeat Regulars (Partial RF)"
        return "Behavioural Low-History (Partial RF)"

    fm = (f + m) / 2.0
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 4 and fm >= 3.5:
        return "Loyal Customers"
    if r >= 4 and f == 1 and m <= 3:
        return "New Customers"
    if r >= 4 and 2 <= f <= 3:
        return "Potential Loyalists"
    if r == 1 and f <= 2:
        return "Hibernating Customers"
    if r <= 2 and f >= 3:
        return "At-Risk Customers"
    return "Regular Shoppers"


def _dist_summary(series: pd.Series) -> Optional[Dict[str, float]]:
    clean = pd.to_numeric(series, errors="coerce").dropna()
    if clean.empty:
        return None
    return {
        "count": int(len(clean)),
        "min": round(float(clean.min()), 4),
        "q25": round(float(clean.quantile(0.25)), 4),
        "median": round(float(clean.median()), 4),
        "mean": round(float(clean.mean()), 4),
        "q75": round(float(clean.quantile(0.75)), 4),
        "max": round(float(clean.max()), 4),
    }


def compute_rfm_and_segments(
    profiles_payload: Dict[str, Any],
    config: IntelligenceConfig,
) -> Dict[str, Any]:
    """
    Compute RFM scores, fitted quantile boundaries, and non-overlapping segments
    strictly from training customer profiles.
    """
    profiles = profiles_payload.get("profiles", [])
    capability = profiles_payload.get("rfm_capability", "PARTIAL_RF_BEHAVIOURAL")
    dataset_id = profiles_payload.get("dataset_id", config.dataset_id)

    if not profiles:
        return {
            "dataset_id": dataset_id,
            "rfm_capability": capability,
            "eligible_customers": 0,
            "rfm_records": [],
            "scoring_boundaries": {},
            "segment_summary": [],
            "distributions": {},
        }

    df = pd.DataFrame(profiles)
    f_scores, f_edges = _score_by_percentile(df["total_orders"], higher_is_better=True)

    if capability == "FULL_RFM":
        r_scores, r_edges = _score_by_percentile(df["recency_days"], higher_is_better=False)
        m_scores, m_edges = _score_by_percentile(df["total_spend"], higher_is_better=True)
    else:
        r_scores = pd.Series([None] * len(df), index=df.index, dtype="object")
        m_scores = pd.Series([None] * len(df), index=df.index, dtype="object")
        r_edges = []
        m_edges = []

    records: List[Dict[str, Any]] = []
    for idx, row in df.iterrows():
        r_val = float(row["recency_days"]) if pd.notna(row.get("recency_days")) else None
        f_val = int(row["total_orders"])
        m_val = float(row["total_spend"]) if pd.notna(row.get("total_spend")) else None
        r_s = int(r_scores.iloc[idx]) if pd.notna(r_scores.iloc[idx]) else None
        f_s = int(f_scores.iloc[idx]) if pd.notna(f_scores.iloc[idx]) else None
        m_s = int(m_scores.iloc[idx]) if pd.notna(m_scores.iloc[idx]) else None

        seg = _classify_rfm_segment(r_s, f_s, m_s, f_val, capability)
        rfm_code = f"{r_s}{f_s}{m_s}" if (r_s and f_s and m_s) else f"NA-{f_s}-NA"

        records.append({
            "canonical_customer_id": row["canonical_customer_id"],
            "dataset_id": dataset_id,
            "rfm_capability": capability,
            "recency_days": r_val,
            "frequency": f_val,
            "monetary": m_val,
            "avg_order_value": float(row["avg_order_value"]) if pd.notna(row.get("avg_order_value")) else None,
            "avg_basket_size": float(row["avg_basket_size"]),
            "r_score": r_s,
            "f_score": f_s,
            "m_score": m_s,
            "rfm_code": rfm_code,
            "rfm_segment": seg,
        })

    rdf = pd.DataFrame(records)
    total_c = len(rdf)
    seg_summary: List[Dict[str, Any]] = []
    for seg_name, grp in rdf.groupby("rfm_segment"):
        cnt = int(len(grp))
        seg_summary.append({
            "segment_name": seg_name,
            "customer_count": cnt,
            "customer_share": round(cnt / float(total_c), 4),
            "mean_recency_days": round(float(grp["recency_days"].mean()), 2) if grp["recency_days"].notna().any() else None,
            "median_recency_days": round(float(grp["recency_days"].median()), 2) if grp["recency_days"].notna().any() else None,
            "mean_frequency": round(float(grp["frequency"].mean()), 2),
            "median_frequency": round(float(grp["frequency"].median()), 2),
            "mean_monetary": round(float(grp["monetary"].mean()), 2) if grp["monetary"].notna().any() else None,
            "median_monetary": round(float(grp["monetary"].median()), 2) if grp["monetary"].notna().any() else None,
            "mean_basket_size": round(float(grp["avg_basket_size"].mean()), 2),
        })
    seg_summary.sort(key=lambda s: (-s["customer_count"], s["segment_name"]))

    return {
        "dataset_id": dataset_id,
        "rfm_capability": capability,
        "eligible_customers": total_c,
        "rfm_records": records,
        "scoring_boundaries": {
            "method": "Deterministic percentile rank quintiles (1..5), fit strictly on training population",
            "recency_higher_is_better": False,
            "recency_quantile_edges_days": [round(x, 4) for x in r_edges],
            "frequency_quantile_edges_orders": [round(x, 4) for x in f_edges],
            "monetary_quantile_edges_inr": [round(x, 2) for x in m_edges],
            "rule_definitions": {
                "Champions": "r >= 4 and f >= 4 and m >= 4",
                "Loyal Customers": "r >= 3 and f >= 4 and (f + m)/2 >= 3.5",
                "New Customers": "r >= 4 and f == 1 and m <= 3",
                "Potential Loyalists": "r >= 4 and 2 <= f <= 3",
                "Hibernating Customers": "r == 1 and f <= 2",
                "At-Risk Customers": "r <= 2 and f >= 3",
                "Regular Shoppers": "All remaining full-RFM training customers",
            },
        },
        "segment_summary": seg_summary,
        "distributions": {
            "recency_days": _dist_summary(rdf["recency_days"]),
            "frequency": _dist_summary(rdf["frequency"]),
            "monetary": _dist_summary(rdf["monetary"]),
        },
    }
