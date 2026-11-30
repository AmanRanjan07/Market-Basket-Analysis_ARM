"""Exact mathematical ranking, coverage, and business-value metrics for Phase 9 evaluation."""

from __future__ import annotations

import math
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple
import numpy as np


def compute_context_ranking_metrics(
    ranked_ids: Sequence[str],
    hidden_targets: Sequence[str],
    k_values: Sequence[int] = (3, 5, 10),
) -> Dict[str, Any]:
    """
    Compute exact per-context ranking metrics supporting single and multiple hidden targets:
    - Deduplicates `ranked_ids` while preserving rank order.
    - Empty `ranked_ids` or fewer than K items cleanly yield 0 hits while dividing Precision@K by K
      (strict standard Top-K slate denominator), Recall@K by |targets|, and NDCG@K by IDCG@K.
    """
    seen = set()
    clean_ranked: List[str] = []
    for item in ranked_ids:
        s = str(item)
        if s not in seen:
            seen.add(s)
            clean_ranked.append(s)

    target_set = {str(t) for t in hidden_targets}
    n_targets = len(target_set)
    if n_targets == 0:
        raise ValueError("Evaluation context must contain at least one hidden target.")

    # Reciprocal Rank of first relevant item
    rr = 0.0
    for idx, cid in enumerate(clean_ranked, start=1):
        if cid in target_set:
            rr = 1.0 / float(idx)
            break

    per_k: Dict[str, float] = {}
    for k in k_values:
        top_k = clean_ranked[:k]
        hits = sum(1 for cid in top_k if cid in target_set)
        hit_ind = 1.0 if hits > 0 else 0.0
        prec = float(hits) / float(k)
        rec = float(hits) / float(n_targets)

        dcg = 0.0
        for rank_idx, cid in enumerate(top_k, start=1):
            if cid in target_set:
                dcg += 1.0 / math.log2(rank_idx + 1.0)
        ideal_len = min(n_targets, k)
        idcg = sum(1.0 / math.log2(i + 1.0) for i in range(1, ideal_len + 1))
        ndcg = (dcg / idcg) if idcg > 0.0 else 0.0

        per_k[f"hit_rate_at_{k}"] = hit_ind
        per_k[f"precision_at_{k}"] = prec
        per_k[f"recall_at_{k}"] = rec
        per_k[f"ndcg_at_{k}"] = ndcg

    per_k["mrr"] = rr
    return per_k


def aggregate_corpus_metrics(
    per_context_rows: Sequence[Dict[str, Any]],
    k_values: Sequence[int] = (3, 5, 10),
    total_catalogue_skus: int = 180,
    total_catalogue_categories: int = 10,
) -> Dict[str, Any]:
    """Aggregate both all-eligible and conditional-on-recommendation metrics with business statistics."""
    n_total = len(per_context_rows)
    covered_rows = [r for r in per_context_rows if r.get("covered")]
    n_covered = len(covered_rows)

    def _mean_metrics(rows: Sequence[Dict[str, Any]]) -> Dict[str, float]:
        if not rows:
            out = {f"{m}_at_{k}": 0.0 for k in k_values for m in ("hit_rate", "precision", "recall", "ndcg")}
            out["mrr"] = 0.0
            return out
        out = {}
        for k in k_values:
            for m in ("hit_rate", "precision", "recall", "ndcg"):
                key = f"{m}_at_{k}"
                out[key] = round(float(np.mean([float(r["metrics"][key]) for r in rows])), 6)
        out["mrr"] = round(float(np.mean([float(r["metrics"]["mrr"]) for r in rows])), 6)
        return out

    unique_skus = set()
    unique_cats = set()
    margins: List[float] = []
    profits: List[float] = []
    novs: List[float] = []
    stabs: List[float] = []
    relevs: List[float] = []
    temps: List[float] = []
    bvs_vals: List[float] = []
    rerank_diffs = 0

    for row in covered_rows:
        for sku in row.get("top5_skus", []):
            unique_skus.add(sku)
        for cat in row.get("top5_cats", []):
            unique_cats.add(cat)
        margins.extend(row.get("top5_margins", []))
        profits.extend(row.get("top5_unit_profits", []))
        novs.extend(row.get("top5_novelties", []))
        stabs.extend(row.get("top5_stabilities", []))
        relevs.extend(row.get("top5_relevances", []))
        temps.extend(row.get("top5_temporals", []))
        bvs_vals.extend(row.get("top5_bvs", []))
        if row.get("reranked_vs_trad_top5"):
            rerank_diffs += 1

    return {
        "evaluated_baskets": n_total,
        "covered_baskets": n_covered,
        "recommendation_availability_rate": round(n_covered / float(n_total), 6) if n_total else 0.0,
        "overall_metrics": _mean_metrics(per_context_rows),
        "conditional_on_recommendation_metrics": _mean_metrics(covered_rows),
        "catalog_and_business_metrics_top5": {
            "unique_recommended_skus": len(unique_skus),
            "sku_catalog_coverage": round(len(unique_skus) / float(max(1, total_catalogue_skus)), 6),
            "unique_recommended_categories": len(unique_cats),
            "category_coverage": round(len(unique_cats) / float(max(1, total_catalogue_categories)), 6),
            "mean_estimated_gross_margin_pct": round(float(np.mean(margins)), 4) if margins else None,
            "mean_estimated_gross_profit_inr": round(float(np.mean(profits)), 4) if profits else None,
            "mean_novelty_score": round(float(np.mean(novs)), 6) if novs else None,
            "mean_stability_score": round(float(np.mean(stabs)), 6) if stabs else None,
            "mean_customer_relevance_score": round(float(np.mean(relevs)), 6) if relevs else None,
            "mean_temporal_relevance_score": round(float(np.mean(temps)), 6) if temps else None,
            "mean_bvs": round(float(np.mean(bvs_vals)), 6) if bvs_vals else None,
            "top5_rerank_rate_vs_traditional": round(rerank_diffs / float(n_covered), 6) if n_covered else 0.0,
        },
    }
