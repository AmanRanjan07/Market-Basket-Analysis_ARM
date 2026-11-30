"""
BasketIQ Phase 4 Reproducible Mining, Parity, Benchmark, and Sensitivity Runner.
Operates strictly on Phase 3 TRAINING splits and writes versioned JSON artifacts under data/artifacts/phase4/.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
AI_DIR = ROOT_DIR / "ai-service"
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from mining import (  # noqa: E402
    MiningConfig,
    load_training_transactions,
    mine_frequent_itemsets_fpgrowth,
    mine_frequent_itemsets_eclat,
    generate_association_rules,
    validate_hand_calculated_fixtures,
    save_mining_artifacts,
    save_comparison_artifact,
    save_threshold_analysis_artifact,
)
from mining.benchmark import run_benchmark_comparison, run_threshold_sensitivity_analysis  # noqa: E402


def run_dataset_pipeline(
    dataset_id: str,
    min_support: float,
    min_confidence: float,
    min_lift: float,
    max_itemset_length: int,
    max_rules: int,
    repetitions: int,
    include_sensitivity: bool,
) -> dict:
    loaded = load_training_transactions(dataset_id)

    outputs = {}
    for algo in ("fp_growth", "eclat"):
        cfg = MiningConfig(
            algorithm=algo,
            dataset_id=dataset_id,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_itemset_length=max_itemset_length,
            max_antecedent_length=min(2, max_itemset_length - 1),
            max_consequent_length=1,
            max_rules=max_rules,
        )
        if algo == "fp_growth":
            itemsets, counts, diag = mine_frequent_itemsets_fpgrowth(loaded.transactions, cfg)
        else:
            itemsets, counts, diag = mine_frequent_itemsets_eclat(loaded.transactions, cfg)

        rules, rule_stats = generate_association_rules(
            counts,
            loaded.total_transactions,
            cfg,
            product_metadata=loaded.product_metadata,
            provenance=loaded.provenance,
        )
        out_dir = save_mining_artifacts(loaded, cfg, itemsets, rules, rule_stats, diag)
        outputs[algo] = {
            "artifact_dir": str(out_dir),
            "itemset_count": len(itemsets),
            "rule_count": len(rules),
            "truncated": bool(rule_stats.get("rules_truncated", False)),
        }

    comparison = run_benchmark_comparison(
        dataset_id=dataset_id,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        max_itemset_length=max_itemset_length,
        repetitions=repetitions,
    )
    comp_path = save_comparison_artifact(dataset_id, comparison)

    sens_path = None
    sensitivity_summary = None
    if include_sensitivity:
        sensitivity = run_threshold_sensitivity_analysis(
            dataset_id=dataset_id,
            support_grid=[0.005, 0.01, 0.02, 0.03, 0.05],
            confidence_grid=[0.10, 0.20, 0.30, 0.50],
            min_lift=min_lift,
            max_itemset_length=max_itemset_length,
        )
        sens_path = str(save_threshold_analysis_artifact(dataset_id, sensitivity))
        sensitivity_summary = len(sensitivity["results"])

    return {
        "dataset_id": dataset_id,
        "training_transactions": loaded.total_transactions,
        "test_transactions_excluded": loaded.test_transactions_excluded,
        "distinct_products": loaded.distinct_products,
        "avg_basket_size": loaded.avg_basket_size,
        "algorithms": outputs,
        "parity_passed": comparison["parity"]["parity_passed"],
        "fp_growth_median_sec": comparison["fp_growth"]["mining_duration_median_sec"],
        "eclat_median_sec": comparison["eclat"]["mining_duration_median_sec"],
        "comparison_artifact": str(comp_path),
        "threshold_analysis_artifact": sens_path,
        "sensitivity_points": sensitivity_summary,
    }


def main():
    parser = argparse.ArgumentParser(description="BasketIQ Phase 4 Mining Pipeline")
    parser.add_argument("--repetitions", type=int, default=3)
    args = parser.parse_args()

    fixture_result = validate_hand_calculated_fixtures()

    synthetic_result = run_dataset_pipeline(
        dataset_id="basketiq_synthetic",
        min_support=0.01,
        min_confidence=0.20,
        min_lift=1.0,
        max_itemset_length=3,
        max_rules=5000,
        repetitions=args.repetitions,
        include_sensitivity=True,
    )

    # Note: legacy_instacart has 225 train orders over 30 items (avg basket ~6.9), much denser than 180-SKU store;
    # run at documented 0.05 support & 0.20 confidence on train split plus full sensitivity grid.
    legacy_result = run_dataset_pipeline(
        dataset_id="legacy_instacart",
        min_support=0.05,
        min_confidence=0.20,
        min_lift=1.0,
        max_itemset_length=3,
        max_rules=5000,
        repetitions=args.repetitions,
        include_sensitivity=True,
    )

    print(json.dumps({
        "hand_calculated_fixture": fixture_result,
        "basketiq_synthetic": synthetic_result,
        "legacy_instacart": legacy_result,
    }, indent=2))


if __name__ == "__main__":
    main()
