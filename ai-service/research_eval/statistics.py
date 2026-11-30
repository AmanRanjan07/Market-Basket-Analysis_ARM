"""Seeded customer-cluster paired bootstrap CIs and paired statistical comparisons."""

from __future__ import annotations

from collections import defaultdict
from typing import Dict, List, Sequence, Tuple
import numpy as np

from .config import BOOTSTRAP_REPLICATES, BOOTSTRAP_SEED


def compute_customer_cluster_bootstrap_ci(
    customer_ids: Sequence[str],
    values: Sequence[float],
    *,
    seed: int = BOOTSTRAP_SEED,
    n_boot: int = BOOTSTRAP_REPLICATES,
) -> Dict[str, float]:
    """
    Compute 95% confidence interval via deterministic customer-level cluster bootstrap
    to respect within-customer repeated transaction dependence.
    """
    if len(customer_ids) != len(values) or not values:
        return {"mean": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n_contexts": 0, "n_customers": 0}

    grouped: Dict[str, List[float]] = defaultdict(list)
    for cid, val in zip(customer_ids, values):
        grouped[str(cid)].append(float(val))

    clusters = list(grouped.values())
    cluster_sums = np.array([sum(g) for g in clusters], dtype=np.float64)
    cluster_counts = np.array([len(g) for g in clusters], dtype=np.float64)
    n_cust = len(clusters)

    rng = np.random.default_rng(seed)
    boot_means = np.empty(n_boot, dtype=np.float64)
    for b in range(n_boot):
        idx = rng.integers(0, n_cust, size=n_cust)
        tot_cnt = float(np.sum(cluster_counts[idx]))
        boot_means[b] = float(np.sum(cluster_sums[idx]) / tot_cnt) if tot_cnt > 0 else 0.0

    obs_mean = float(np.mean(values))
    return {
        "mean": round(obs_mean, 6),
        "ci_low": round(float(np.percentile(boot_means, 2.5)), 6),
        "ci_high": round(float(np.percentile(boot_means, 97.5)), 6),
        "n_contexts": len(values),
        "n_customers": n_cust,
    }


def paired_customer_cluster_comparison(
    customer_ids: Sequence[str],
    values_a: Sequence[float],
    values_b: Sequence[float],
    *,
    label_a: str,
    label_b: str,
    metric_name: str,
    seed: int = BOOTSTRAP_SEED,
    n_boot: int = BOOTSTRAP_REPLICATES,
) -> Dict[str, object]:
    """
    Compare system B against reference A over identical evaluation contexts:
    computes paired diff (B - A), relative diff, 95% cluster-bootstrap CI, and paired sign-flip p-value.
    """
    if not (len(customer_ids) == len(values_a) == len(values_b)) or not values_a:
        raise ValueError("Paired comparison inputs must share non-empty identical length.")

    diffs = [float(b) - float(a) for a, b in zip(values_a, values_b)]
    grouped: Dict[str, List[float]] = defaultdict(list)
    for cid, d in zip(customer_ids, diffs):
        grouped[str(cid)].append(d)

    clusters = list(grouped.values())
    cluster_sums = np.array([sum(g) for g in clusters], dtype=np.float64)
    cluster_counts = np.array([len(g) for g in clusters], dtype=np.float64)
    n_cust = len(clusters)
    total_cnt = float(np.sum(cluster_counts))
    obs_diff = float(np.sum(cluster_sums) / total_cnt) if total_cnt > 0 else 0.0

    mean_a = float(np.mean(values_a))
    mean_b = float(np.mean(values_b))
    rel_diff_pct = (obs_diff / abs(mean_a) * 100.0) if abs(mean_a) > 1e-12 else None

    rng = np.random.default_rng(seed)
    boot_diffs = np.empty(n_boot, dtype=np.float64)
    perm_ge = 0
    for b in range(n_boot):
        idx = rng.integers(0, n_cust, size=n_cust)
        b_cnt = float(np.sum(cluster_counts[idx]))
        boot_diffs[b] = float(np.sum(cluster_sums[idx]) / b_cnt) if b_cnt > 0 else 0.0

        # Paired customer-level random sign-flip test under H0: E[B - A] == 0
        signs = rng.choice([-1.0, 1.0], size=n_cust)
        perm_stat = float(np.sum(cluster_sums * signs) / total_cnt)
        if abs(perm_stat) >= abs(obs_diff) - 1e-12:
            perm_ge += 1

    ci_low = float(np.percentile(boot_diffs, 2.5))
    ci_high = float(np.percentile(boot_diffs, 97.5))
    p_val = float((perm_ge + 1) / (n_boot + 1))

    return {
        "metric": metric_name,
        "baseline_a": label_a,
        "challenger_b": label_b,
        "mean_a": round(mean_a, 6),
        "mean_b": round(mean_b, 6),
        "abs_diff_b_minus_a": round(obs_diff, 6),
        "rel_diff_pct": round(rel_diff_pct, 2) if rel_diff_pct is not None else None,
        "ci_95_low": round(ci_low, 6),
        "ci_95_high": round(ci_high, 6),
        "two_sided_cluster_p_value": round(p_val, 4),
        "statistically_distinguishable_at_0_05": bool(p_val < 0.05 and (ci_low > 0.0 or ci_high < 0.0)),
        "n_contexts": len(values_a),
        "n_customers": n_cust,
    }
