"""
Reproducible Algorithm Benchmarking (FP-Growth vs ECLAT) & Sensitivity Analysis Runner.
Strictly operates on training split transactions and captures real stage timings & peak memory.
"""

import platform
import statistics
import time
import tracemalloc
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from .association_rules import generate_association_rules
from .config import MiningConfig
from .eclat import mine_frequent_itemsets_eclat
from .encoding import encode_for_fp_growth, build_vertical_tid_sets, encode_transactions
from .fp_growth import mine_frequent_itemsets_fpgrowth
from .transaction_loader import LoadedTransactions, load_training_transactions
from .validation import compare_fp_growth_vs_eclat


def _summarize_distribution(values: List[float]) -> Dict[str, Any]:
    if not values:
        return {"count": 0, "min": None, "median": None, "mean": None, "max": None}
    return {
        "count": len(values),
        "min": round(float(min(values)), 6),
        "median": round(float(statistics.median(values)), 6),
        "mean": round(float(statistics.fmean(values)), 6),
        "max": round(float(max(values)), 6),
    }


def benchmark_single_algorithm(
    loaded: LoadedTransactions,
    algorithm: str,
    config: MiningConfig,
    repetitions: int = 3,
) -> Dict[str, Any]:
    """
    Execute repeatable timed runs separating encoding, mining, and rule generation
    with peak Python heap measurement via tracemalloc.
    """
    encode_times: List[float] = []
    mine_times: List[float] = []
    rule_times: List[float] = []
    total_times: List[float] = []
    peak_memory_kb = 0.0

    last_itemsets = []
    last_rules = []
    last_diag: Dict[str, Any] = {}

    for _ in range(max(1, repetitions)):
        tracemalloc.start()
        t_start = time.perf_counter()

        t_enc0 = time.perf_counter()
        if algorithm == "fp_growth":
            sparse_df, cols = encode_for_fp_growth(loaded.transactions)
            vertical_tids = build_vertical_tid_sets(loaded.transactions)
            enc = encode_transactions(loaded.transactions) if False else None
            # Reuse exact pre-encoded objects cleanly
            from .encoding import EncodedTransactions
            enc = EncodedTransactions(
                total_transactions=loaded.total_transactions,
                items=cols,
                sparse_df=sparse_df,
                vertical_tids=vertical_tids,
                item_support_counts={k: len(v) for k, v in vertical_tids.items()},
            )
        else:
            vertical_tids = build_vertical_tid_sets(loaded.transactions)
            from .encoding import EncodedTransactions
            enc = EncodedTransactions(
                total_transactions=loaded.total_transactions,
                items=sorted(vertical_tids.keys()),
                sparse_df=None,
                vertical_tids=vertical_tids,
                item_support_counts={k: len(v) for k, v in vertical_tids.items()},
            )
        t_enc1 = time.perf_counter()

        t_mine0 = time.perf_counter()
        if algorithm == "fp_growth":
            itemsets, counts, diag = mine_frequent_itemsets_fpgrowth(loaded.transactions, config, encoded=enc)
        else:
            itemsets, counts, diag = mine_frequent_itemsets_eclat(loaded.transactions, config, encoded=enc)
        t_mine1 = time.perf_counter()

        t_rule0 = time.perf_counter()
        rules, rule_diag = generate_association_rules(
            counts, loaded.total_transactions, config, loaded.product_metadata, loaded.provenance
        )
        t_rule1 = time.perf_counter()

        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        peak_memory_kb = max(peak_memory_kb, peak_bytes / 1024.0)
        encode_times.append(t_enc1 - t_enc0)
        mine_times.append(t_mine1 - t_mine0)
        rule_times.append(t_rule1 - t_rule0)
        total_times.append(t_rule1 - t_start)

        last_itemsets = itemsets
        last_rules = rules
        last_diag = {**diag, **rule_diag}

    by_length: Dict[str, int] = {}
    for it in last_itemsets:
        k = str(it["length"])
        by_length[k] = by_length.get(k, 0) + 1

    return {
        "algorithm": algorithm,
        "repetitions": repetitions,
        "total_training_transactions": loaded.total_transactions,
        "distinct_products": loaded.distinct_products,
        "avg_basket_size": loaded.avg_basket_size,
        "min_support": config.min_support,
        "min_confidence": config.min_confidence,
        "min_lift": config.min_lift,
        "max_itemset_length": config.max_itemset_length,
        "frequent_itemset_count": len(last_itemsets),
        "frequent_itemsets_by_length": by_length,
        "association_rule_count": len(last_rules),
        "encoding_duration_median_sec": round(statistics.median(encode_times), 6),
        "mining_duration_median_sec": round(statistics.median(mine_times), 6),
        "rule_generation_duration_median_sec": round(statistics.median(rule_times), 6),
        "total_duration_median_sec": round(statistics.median(total_times), 6),
        "total_duration_std_sec": round(statistics.stdev(total_times), 6) if len(total_times) > 1 else 0.0,
        "peak_memory_kb": round(peak_memory_kb, 2),
        "diagnostics": last_diag,
    }


def run_benchmark_comparison(
    dataset_id: str,
    min_support: float = 0.01,
    min_confidence: float = 0.20,
    min_lift: float = 1.0,
    max_itemset_length: int = 3,
    max_antecedent_length: int = 2,
    max_consequent_length: int = 1,
    repetitions: int = 3,
) -> Dict[str, Any]:
    """Run controlled FP-Growth vs ECLAT benchmark + full parity check on training data."""
    t_load0 = time.perf_counter()
    loaded = load_training_transactions(dataset_id)
    load_sec = time.perf_counter() - t_load0

    fp_cfg = MiningConfig(
        algorithm="fp_growth",
        dataset_id=dataset_id,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        max_itemset_length=max_itemset_length,
        max_antecedent_length=max_antecedent_length,
        max_consequent_length=max_consequent_length,
        max_rules=100000,
    )
    ec_cfg = fp_cfg.model_copy(update={"algorithm": "eclat"})

    fp_bench = benchmark_single_algorithm(loaded, "fp_growth", fp_cfg, repetitions=repetitions)
    ec_bench = benchmark_single_algorithm(loaded, "eclat", ec_cfg, repetitions=repetitions)
    parity = compare_fp_growth_vs_eclat(
        loaded,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        max_itemset_length=max_itemset_length,
        max_antecedent_length=max_antecedent_length,
        max_consequent_length=max_consequent_length,
        max_rules=100000,
    )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_id": dataset_id,
        "provenance": loaded.provenance,
        "split_strategy": loaded.split_strategy,
        "input_dataset_hash": loaded.input_dataset_hash,
        "training_split_hash": loaded.training_split_hash,
        "test_transactions_excluded": loaded.test_transactions_excluded,
        "data_loading_duration_sec": round(load_sec, 6),
        "environment": {
            "python_version": platform.python_version(),
            "platform": platform.system(),
            "machine": platform.machine(),
        },
        "fp_growth": fp_bench,
        "eclat": ec_bench,
        "parity": parity,
    }


def run_threshold_sensitivity_analysis(
    dataset_id: str,
    support_grid: Optional[List[float]] = None,
    confidence_grid: Optional[List[float]] = None,
    min_lift: float = 1.0,
    max_itemset_length: int = 3,
) -> Dict[str, Any]:
    """
    Evaluate support x confidence grid strictly on training data (never held-out test).
    Records frequent-itemset counts, rule counts, product coverage, rule coverage, timings,
    and metric distributions across tested settings.
    """
    loaded = load_training_transactions(dataset_id)
    enc = encode_transactions(loaded.transactions)

    supports = support_grid or [0.005, 0.01, 0.02, 0.03, 0.05]
    confidences = confidence_grid or [0.10, 0.20, 0.30, 0.50]

    results: List[Dict[str, Any]] = []
    for supp in supports:
        # Mine frequent itemsets once per support threshold
        base_cfg = MiningConfig(
            algorithm="fp_growth",
            dataset_id=dataset_id,
            min_support=supp,
            min_confidence=0.0,
            min_lift=min_lift,
            max_itemset_length=max_itemset_length,
            max_rules=100000,
        )
        t_m0 = time.perf_counter()
        itemsets, counts, diag = mine_frequent_itemsets_fpgrowth(loaded.transactions, base_cfg, encoded=enc)
        mine_sec = time.perf_counter() - t_m0

        for conf in confidences:
            r_cfg = base_cfg.model_copy(update={"min_confidence": conf})
            t_r0 = time.perf_counter()
            rules, _ = generate_association_rules(
                counts, loaded.total_transactions, r_cfg, loaded.product_metadata, loaded.provenance
            )
            rule_sec = time.perf_counter() - t_r0

            covered_products = set()
            antecedents_with_rule = set()
            for r in rules:
                for p in r["antecedent"]:
                    covered_products.add(p)
                    antecedents_with_rule.add(p)
                for p in r["consequent"]:
                    covered_products.add(p)

            prod_cov = (len(covered_products) / float(loaded.distinct_products)) if loaded.distinct_products else 0.0
            # Rule coverage: fraction of training transactions matching at least one rule antecedent
            tx_matched = 0
            if rules:
                rule_ants = [frozenset(r["antecedent"]) for r in rules]
                for basket in loaded.transactions:
                    b_set = frozenset(basket)
                    if any(ant.issubset(b_set) for ant in rule_ants):
                        tx_matched += 1
            rule_cov = (tx_matched / float(loaded.total_transactions)) if loaded.total_transactions else 0.0

            results.append({
                "min_support": supp,
                "min_confidence": conf,
                "min_lift": min_lift,
                "max_itemset_length": max_itemset_length,
                "frequent_itemset_count": len(itemsets),
                "association_rule_count": len(rules),
                "unique_products_in_rules": len(covered_products),
                "product_coverage_ratio": round(prod_cov, 4),
                "transaction_rule_coverage_ratio": round(rule_cov, 4),
                "mining_duration_sec": round(mine_sec, 6),
                "rule_generation_duration_sec": round(rule_sec, 6),
                "support_distribution": _summarize_distribution([r["support"] for r in rules]),
                "confidence_distribution": _summarize_distribution([r["confidence"] for r in rules]),
                "lift_distribution": _summarize_distribution([r["lift"] for r in rules if r["lift"] is not None]),
            })

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_id": dataset_id,
        "total_training_transactions": loaded.total_transactions,
        "distinct_products": loaded.distinct_products,
        "provenance": loaded.provenance,
        "split_strategy": loaded.split_strategy,
        "input_dataset_hash": loaded.input_dataset_hash,
        "training_split_hash": loaded.training_split_hash,
        "support_grid": supports,
        "confidence_grid": confidences,
        "results": results,
    }
