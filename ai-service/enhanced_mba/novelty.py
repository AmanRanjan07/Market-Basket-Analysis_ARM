"""
Recommendation Novelty Component (N) for Phase 6 Enhanced MBA.
Computes global self-information (-log2 p_smooth(i)) normalized strictly on training items
meeting minimum support evidence, optionally combined with customer-specific unfamiliarity
only when verified historical purchases exist (cold-start falls back cleanly to global novelty).
"""

import math
from typing import Any, Dict, Optional
import pandas as pd

from .config import EnhancedMBAConfig
from .normalization import apply_minmax, clip01, fit_minmax_params


def compute_self_information(purchase_probability: float) -> float:
    if purchase_probability <= 0.0:
        raise ValueError("Purchase probability must be positive for -log2(p)")
    return -math.log2(float(purchase_probability))


def fit_novelty_catalog(
    items_df: pd.DataFrame,
    total_transactions: int,
    catalogue_product_ids: Optional[list] = None,
    config: Optional[EnhancedMBAConfig] = None,
) -> Dict[str, Any]:
    """
    Compute smoothed purchase probability and raw self-information on TRAINING data only:
      p_smooth(i) = (orders_with_i + alpha) / (N_train + alpha * |V|)
      I(i) = -log2(p_smooth(i))
    Normalizes over products with order_count >= min_support_count so unobserved items cannot hijack max score.
    """
    cfg = config or EnhancedMBAConfig()
    alpha = float(cfg.novelty_laplace_alpha)
    min_cnt = int(cfg.novelty_min_global_support_count)

    counts = items_df.groupby("canonical_product_id")["canonical_transaction_id"].nunique().to_dict() if not items_df.empty else {}
    all_pids = sorted(set(counts.keys()).union(set(catalogue_product_ids or [])))
    vocab_size = max(1, len(all_pids))

    raw_info: Dict[str, Dict[str, Any]] = {}
    eligible_info_vals = []

    denom = float(total_transactions) + alpha * float(vocab_size)
    for pid in all_pids:
        cnt = int(counts.get(pid, 0))
        if denom <= 0:
            continue
        p_smooth = (cnt + alpha) / denom
        if p_smooth <= 0.0:
            continue
        bits = compute_self_information(p_smooth)
        eligible = cnt >= min_cnt
        if eligible:
            eligible_info_vals.append(bits)
        raw_info[pid] = {
            "canonical_product_id": pid,
            "training_order_count": cnt,
            "smoothed_probability": round(p_smooth, 8),
            "raw_self_information_bits": round(bits, 6),
            "reliable_evidence": eligible,
        }

    norm_params = fit_minmax_params(eligible_info_vals, use_log1p=False)
    for pid, entry in raw_info.items():
        if entry["reliable_evidence"]:
            entry["global_novelty_norm"] = round(
                apply_minmax(entry["raw_self_information_bits"], norm_params, constant_default=0.5) or 0.0, 6
            )
        else:
            # Zero/rare unbacked items do NOT automatically get maximum novelty 1.0
            entry["global_novelty_norm"] = None

    return {
        "total_training_transactions": total_transactions,
        "vocabulary_size": vocab_size,
        "laplace_alpha": alpha,
        "min_global_support_count": min_cnt,
        "normalization_params": norm_params,
        "by_product_id": raw_info,
    }


def compute_novelty_score(
    canonical_product_id: str,
    novelty_catalog: Dict[str, Any],
    customer_history_tier: str,
    prod_affinity_entry: Optional[Dict[str, Any]],
    config: EnhancedMBAConfig,
) -> Dict[str, Any]:
    entry = novelty_catalog.get("by_product_id", {}).get(canonical_product_id)
    if not entry or entry.get("global_novelty_norm") is None:
        return {
            "available": False,
            "score": None,
            "global_novelty_norm": None,
            "customer_unfamiliarity": None,
            "reason": "INSUFFICIENT_GLOBAL_SUPPORT_FOR_NOVELTY",
        }

    glob_norm = float(entry["global_novelty_norm"])
    if customer_history_tier in ("ESTABLISHED_HISTORY", "LIMITED_HISTORY"):
        freq = float(prod_affinity_entry["customer_order_frequency"]) if prod_affinity_entry else 0.0
        unfam = clip01(1.0 - freq)
        combined = config.novelty_w_global * glob_norm + config.novelty_w_customer_unfamiliarity * unfam
        return {
            "available": True,
            "score": clip01(combined),
            "global_novelty_norm": round(glob_norm, 6),
            "customer_unfamiliarity": round(unfam, 6),
            "raw_self_information_bits": entry["raw_self_information_bits"],
            "mode": "GLOBAL_PLUS_CUSTOMER_UNFAMILIARITY",
        }

    # Cold-start / anonymous: global novelty only (never fabricate unfamiliarity!)
    return {
        "available": True,
        "score": clip01(glob_norm),
        "global_novelty_norm": round(glob_norm, 6),
        "customer_unfamiliarity": None,
        "raw_self_information_bits": entry["raw_self_information_bits"],
        "mode": "GLOBAL_NOVELTY_ONLY_COLD_START",
    }
