"""
Temporal Association Stability Component (S) for Phase 6 Enhanced MBA.
Evaluates rule consistency across non-overlapping equal-volume chronological training windows.
Does NOT fabricate stability when calendar timestamps are absent (Legacy Dataset A).
"""

import statistics
from typing import Any, Dict, FrozenSet, List, Optional, Tuple
import pandas as pd

from .config import EnhancedMBAConfig
from .normalization import clip01


def compute_rule_stability_from_windows(
    window_baskets: List[List[FrozenSet[str]]],
    rules: List[Dict[str, Any]],
    min_window_ant_count: int = 5,
    min_supported_windows: int = 2,
) -> Dict[str, Dict[str, Any]]:
    """
    Evaluate each rule A -> B over chronologically ordered historical windows:
      - A window has sufficient evidence iff count_w(A) >= min_window_ant_count and count_w(A U B) >= 1.
      - Windows without sufficient antecedent evidence are NOT treated as 0-confidence failures;
        they reduce window coverage instead.
      - Rules with < min_supported_windows (default 2) are returned with available=False (no single-window fluke = 1.0).
      - S = coverage * (0.50 * confidence_consistency + 0.50 * positive_persistence) in [0, 1],
        where confidence_consistency = 1 / (1 + std(conf_w) / max(mean(conf_w), 1e-6))
        and positive_persistence = fraction of supported windows with lift_w > 1.0.
    """
    w_total = len(window_baskets)
    results: Dict[str, Dict[str, Any]] = {}
    if w_total == 0:
        return results

    for rule in rules:
        rid = rule["rule_id"]
        ant = frozenset(rule["antecedent"])
        cons = frozenset(rule["consequent"])

        supported_details: List[Dict[str, Any]] = []
        confs: List[float] = []
        lifts: List[float] = []

        for w_idx, b_list in enumerate(window_baskets, start=1):
            n_w = len(b_list)
            if n_w == 0:
                continue
            ant_cnt = sum(1 for b in b_list if ant.issubset(b))
            if ant_cnt < min_window_ant_count:
                continue
            cons_cnt = sum(1 for b in b_list if cons.issubset(b))
            joint_cnt = sum(1 for b in b_list if ant.issubset(b) and cons.issubset(b))
            if joint_cnt < 1 or cons_cnt == 0:
                continue

            conf_w = joint_cnt / float(ant_cnt)
            lift_w = conf_w / (cons_cnt / float(n_w))
            confs.append(conf_w)
            lifts.append(lift_w)
            supported_details.append({
                "window_index": w_idx,
                "window_transactions": n_w,
                "antecedent_count": ant_cnt,
                "joint_count": joint_cnt,
                "window_confidence": round(conf_w, 6),
                "window_lift": round(lift_w, 6),
            })

        n_supp = len(supported_details)
        if n_supp < min_supported_windows:
            results[rid] = {
                "rule_id": rid,
                "available": False,
                "score": None,
                "supported_windows": n_supp,
                "total_windows": w_total,
                "coverage": round(n_supp / float(w_total), 6),
                "reason": "INSUFFICIENT_SUPPORTED_WINDOWS",
                "windows": supported_details,
            }
            continue

        coverage = n_supp / float(w_total)
        mean_conf = statistics.fmean(confs)
        std_conf = statistics.pstdev(confs) if n_supp > 1 else 0.0
        cv_conf = std_conf / max(mean_conf, 1e-6)
        conf_consistency = 1.0 / (1.0 + cv_conf)
        pos_persistence = sum(1 for lf in lifts if lf > 1.0) / float(n_supp)

        raw_s = coverage * (0.50 * conf_consistency + 0.50 * pos_persistence)
        results[rid] = {
            "rule_id": rid,
            "available": True,
            "score": clip01(raw_s),
            "supported_windows": n_supp,
            "total_windows": w_total,
            "coverage": round(coverage, 6),
            "confidence_consistency": round(conf_consistency, 6),
            "positive_persistence": round(pos_persistence, 6),
            "mean_window_confidence": round(mean_conf, 6),
            "std_window_confidence": round(std_conf, 6),
            "windows": supported_details,
        }
    return results


def build_chronological_training_windows(
    orders_df: pd.DataFrame,
    items_df: pd.DataFrame,
    num_windows: int = 4,
) -> Optional[List[List[FrozenSet[str]]]]:
    """Split chronological timestamped training baskets cleanly into W non-overlapping equal-volume windows."""
    if orders_df.empty or "_ts_utc" not in orders_df.columns or not orders_df["_ts_utc"].notna().all():
        return None
    ordered_tx = (
        orders_df[["canonical_transaction_id", "_ts_utc"]]
        .sort_values(["_ts_utc", "canonical_transaction_id"])["canonical_transaction_id"]
        .tolist()
    )
    if len(ordered_tx) < num_windows * 2:
        return None

    tx_to_items: Dict[str, FrozenSet[str]] = {
        str(tx): frozenset(grp["canonical_product_id"].astype(str))
        for tx, grp in items_df.groupby("canonical_transaction_id")
    }
    chunk_size = len(ordered_tx) // num_windows
    windows: List[List[FrozenSet[str]]] = []
    for w in range(num_windows):
        start = w * chunk_size
        end = len(ordered_tx) if w == num_windows - 1 else (w + 1) * chunk_size
        windows.append([tx_to_items.get(tid, frozenset()) for tid in ordered_tx[start:end]])
    return windows


def compute_dataset_rule_stability(
    dataset_id: str,
    orders_df: pd.DataFrame,
    items_df: pd.DataFrame,
    rules: List[Dict[str, Any]],
    has_calendar_dates: bool,
    config: EnhancedMBAConfig,
) -> Dict[str, Any]:
    if not has_calendar_dates:
        # Section 18: Legacy Instacart lacks calendar timestamps; never pretend sequences are chronological months
        return {
            "dataset_id": dataset_id,
            "available": False,
            "reason": "UNAVAILABLE_NO_CALENDAR_TIMESTAMPS",
            "total_windows": 0,
            "by_rule_id": {
                r["rule_id"]: {"rule_id": r["rule_id"], "available": False, "score": None, "reason": "UNAVAILABLE_NO_CALENDAR_TIMESTAMPS"}
                for r in rules
            },
        }

    windows = build_chronological_training_windows(orders_df, items_df, num_windows=config.stability_num_windows)
    if not windows:
        return {
            "dataset_id": dataset_id,
            "available": False,
            "reason": "INSUFFICIENT_TRANSACTIONS_FOR_WINDOWS",
            "total_windows": 0,
            "by_rule_id": {},
        }

    by_rule = compute_rule_stability_from_windows(
        windows,
        rules,
        min_window_ant_count=config.stability_min_window_antecedent_count,
        min_supported_windows=config.stability_min_supported_windows,
    )
    return {
        "dataset_id": dataset_id,
        "available": True,
        "window_policy": f"{config.stability_num_windows}_equal_volume_chronological_windows",
        "total_windows": len(windows),
        "window_sizes": [len(w) for w in windows],
        "rules_with_valid_stability": sum(1 for v in by_rule.values() if v.get("available")),
        "by_rule_id": by_rule,
    }
