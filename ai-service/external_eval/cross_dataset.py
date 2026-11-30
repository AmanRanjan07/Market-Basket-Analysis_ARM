"""Honest Cross-Dataset Comparative Synthesis across Dataset A (Legacy), Dataset B (UCI Real-World), and Dataset C (BasketIQ Synthetic)."""

from __future__ import annotations

import json
from typing import Any, Dict

from .config import (
    DATA_PROCESSED_DIR,
    DATASET_ID,
    PHASE4_EXT_DIR,
    PHASE5_EXT_DIR,
    PHASE9_EXT_DIR,
    REPO_ROOT,
)


def build_cross_dataset_comparison() -> Dict[str, Any]:
    p9_dir = REPO_ROOT / "data" / "artifacts" / "phase9"
    p4_root = REPO_ROOT / "data" / "artifacts" / "phase4"
    p5_root = REPO_ROOT / "data" / "artifacts" / "phase5"
    proc_root = REPO_ROOT / "data" / "processed"

    fe_sc = json.loads((p9_dir / "final_evaluation_results.json").read_text(encoding="utf-8"))
    fe_uci = json.loads((PHASE9_EXT_DIR / "final_evaluation_results.json").read_text(encoding="utf-8"))
    stats_uci = json.loads((PHASE9_EXT_DIR / "statistical_uncertainty_results.json").read_text(encoding="utf-8"))
    stats_sc = json.loads((p9_dir / "statistical_uncertainty_results.json").read_text(encoding="utf-8"))

    dq_a = json.loads((proc_root / "legacy_instacart_clean" / "data_quality_report.json").read_text(encoding="utf-8"))
    dq_b = json.loads((DATA_PROCESSED_DIR / "data_quality_report.json").read_text(encoding="utf-8"))
    dq_c = json.loads((proc_root / "basketiq_synthetic_clean" / "data_quality_report.json").read_text(encoding="utf-8"))

    cmp_a = json.loads((p4_root / "legacy_instacart" / "algorithm_comparison.json").read_text(encoding="utf-8"))
    cmp_b = json.loads((PHASE4_EXT_DIR / "algorithm_comparison.json").read_text(encoding="utf-8"))
    cmp_b015 = json.loads((PHASE4_EXT_DIR / "algorithm_comparison_0_015.json").read_text(encoding="utf-8"))
    cmp_c = json.loads((p4_root / "basketiq_synthetic" / "algorithm_comparison.json").read_text(encoding="utf-8"))

    km_a = json.loads((p5_root / "legacy_instacart" / "clustering_evaluation.json").read_text(encoding="utf-8"))
    km_b = json.loads((PHASE5_EXT_DIR / "clustering_evaluation.json").read_text(encoding="utf-8"))
    km_c = json.loads((p5_root / "basketiq_synthetic" / "clustering_evaluation.json").read_text(encoding="utf-8"))

    def _pick(fe_list, name):
        return next((b for b in fe_list if b["variant"] == name), None)

    b_a_trad = _pick(fe_sc["datasets"]["legacy_instacart"]["baselines"], "traditional_0.05")
    b_a_enh = _pick(fe_sc["datasets"]["legacy_instacart"]["baselines"], "enhanced_balanced_0.05")
    b_a_pop = _pick(fe_sc["datasets"]["legacy_instacart"]["baselines"], "popularity_baseline")

    b_b_pop = _pick(fe_uci["baselines"], "popularity_baseline")
    b_b_trad = _pick(fe_uci["baselines"], "traditional_0.015")
    b_b_enh = _pick(fe_uci["baselines"], "enhanced_balanced_0.015")
    b_b_as = _pick(fe_uci["baselines"], "association_plus_stability_0.015")

    b_c_pop = _pick(fe_sc["datasets"]["basketiq_synthetic"]["baselines"], "popularity_baseline")
    b_c_trad = _pick(fe_sc["datasets"]["basketiq_synthetic"]["baselines"], "traditional_0.005")
    b_c_enh = _pick(fe_sc["datasets"]["basketiq_synthetic"]["baselines"], "enhanced_balanced_0.005")
    b_c_as = _pick(fe_sc["datasets"]["basketiq_synthetic"]["baselines"], "association_plus_stability_0.005")

    datasets = [
        {
            "datasetId": "legacy_instacart",
            "groupLabel": "Dataset A",
            "provenanceBadge": "LEGACY SYNTHETIC DATASET",
            "title": "Legacy Exploratory Instacart Sample",
            "currency": "None (No price attributes)",
            "categoriesAvailable": False,
            "costsAvailable": False,
            "timestampsAvailable": False,
            "rawRecords": dq_a["source_counts"]["source_orders"],
            "cleanInvoices": dq_a["clean_transaction_count"],
            "uniqueProducts": dq_a["source_counts"]["source_products"],
            "identifiedCustomers": dq_a["split_summary"]["train_transactions"],
            "meanBasketSize": dq_a["basket_size_distribution"]["mean_size"],
            "medianBasketSize": dq_a["basket_size_distribution"]["median_size"],
            "primaryMinSupport": 0.05,
            "frequentItemsets": cmp_a["fp_growth"]["frequent_itemset_count"],
            "associationRules": cmp_a["fp_growth"]["association_rule_count"],
            "fpGrowthMiningSec": cmp_a["fp_growth"]["mining_duration_median_sec"],
            "eclatMiningSec": cmp_a["eclat"]["mining_duration_median_sec"],
            "kmeansK": km_a.get("selected_k"),
            "silhouette": km_a.get("selection_metrics", {}).get("silhouette_score"),
            "heldOutEligible": fe_sc["datasets"]["legacy_instacart"]["denominators"]["eligible_multi_item_baskets"],
            "popularityHR5": b_a_pop["overall_metrics"]["hit_rate_at_5"],
            "traditionalHR5": b_a_trad["overall_metrics"]["hit_rate_at_5"],
            "enhancedBalancedHR5": b_a_enh["overall_metrics"]["hit_rate_at_5"],
            "assocStabilityHR5": None,
            "traditionalNDCG5": b_a_trad["overall_metrics"]["ndcg_at_5"],
            "enhancedBalancedNDCG5": b_a_enh["overall_metrics"]["ndcg_at_5"],
            "availabilityRate": b_a_trad["recommendation_availability_rate"],
            "traditionalMarginPct": None,
            "enhancedMarginPct": None,
            "traditionalNovelty": b_a_trad["catalog_and_business_metrics_top5"]["mean_novelty_score"],
            "enhancedNovelty": b_a_enh["catalog_and_business_metrics_top5"]["mean_novelty_score"],
            "pValueEnhVsTradHR5": None,
            "scientificInterpretation": (
                "Tiny 30-SKU dense sample (n=75 test); staple rule confidence wins (0.9467 vs 0.8267) because novelty steers away from repeat staples and cost/dates are unavailable."
            ),
        },
        {
            "datasetId": DATASET_ID,
            "groupLabel": "Dataset B",
            "provenanceBadge": "REAL-WORLD PUBLIC DATASET",
            "title": "UCI Online Retail II (Genuine UK Gift/Wholesale)",
            "currency": "GBP (£)",
            "categoriesAvailable": False,
            "costsAvailable": False,
            "timestampsAvailable": True,
            "rawRecords": dq_b["raw_counts"]["raw_transaction_lines"],
            "cleanInvoices": dq_b["clean_counts"]["clean_transaction_count"],
            "uniqueProducts": dq_b["clean_counts"]["unique_products"],
            "identifiedCustomers": dq_b["clean_counts"]["identified_customers"],
            "meanBasketSize": dq_b["basket_size_distribution"]["mean_size"],
            "medianBasketSize": dq_b["basket_size_distribution"]["median_size"],
            "primaryMinSupport": 0.015,
            "frequentItemsets": cmp_b015["fp_growth"]["frequent_itemset_count"],
            "associationRules": cmp_b015["fp_growth"]["association_rule_count"],
            "fpGrowthMiningSec": cmp_b015["fp_growth"]["mining_duration_median_sec"],
            "eclatMiningSec": cmp_b015["eclat"]["mining_duration_median_sec"],
            "kmeansK": km_b.get("selected_k"),
            "silhouette": km_b.get("selection_metrics", {}).get("silhouette_score"),
            "heldOutEligible": fe_uci["denominators"]["eligible_multi_item_baskets"],
            "popularityHR5": b_b_pop["overall_metrics"]["hit_rate_at_5"],
            "traditionalHR5": b_b_trad["overall_metrics"]["hit_rate_at_5"],
            "enhancedBalancedHR5": b_b_enh["overall_metrics"]["hit_rate_at_5"],
            "assocStabilityHR5": b_b_as["overall_metrics"]["hit_rate_at_5"],
            "traditionalNDCG5": b_b_trad["overall_metrics"]["ndcg_at_5"],
            "enhancedBalancedNDCG5": b_b_enh["overall_metrics"]["ndcg_at_5"],
            "availabilityRate": b_b_trad["recommendation_availability_rate"],
            "traditionalMarginPct": None,
            "enhancedMarginPct": None,
            "traditionalNovelty": b_b_trad["catalog_and_business_metrics_top5"]["mean_novelty_score"],
            "enhancedNovelty": b_b_enh["catalog_and_business_metrics_top5"]["mean_novelty_score"],
            "pValueEnhVsTradHR5": stats_uci["paired_comparisons"][0]["two_sided_cluster_p_value"],
            "scientificInterpretation": (
                "Large 4,723-SKU UK wholesale/gift commerce (n=7,366 held-out): rules beat popularity 2.78x (0.0634 vs 0.0228), while renormalized Enhanced Balanced (-3.64%, p=0.041) trails Traditional on raw HR@5 because category labels & cost margins are absent and Q4 wholesale repeat orders favor pure staple rule strength + stability (0.0624, p=0.381 NS)."
            ),
        },
        {
            "datasetId": "basketiq_synthetic",
            "groupLabel": "Dataset C",
            "provenanceBadge": "SYNTHETIC DEMONSTRATION DATASET",
            "title": "BasketIQ Supermarket Demonstration (180 Indian SKUs)",
            "currency": "INR (₹)",
            "categoriesAvailable": True,
            "costsAvailable": True,
            "timestampsAvailable": True,
            "rawRecords": dq_c["source_counts"]["source_orders"],
            "cleanInvoices": dq_c["clean_transaction_count"],
            "uniqueProducts": dq_c["source_counts"]["source_products"],
            "identifiedCustomers": dq_c["source_counts"]["source_customers"],
            "meanBasketSize": dq_c["basket_size_distribution"]["mean_size"],
            "medianBasketSize": dq_c["basket_size_distribution"]["median_size"],
            "primaryMinSupport": 0.005,
            "frequentItemsets": cmp_c["fp_growth"]["frequent_itemset_count"],
            "associationRules": cmp_c["fp_growth"]["association_rule_count"],
            "fpGrowthMiningSec": cmp_c["fp_growth"]["mining_duration_median_sec"],
            "eclatMiningSec": cmp_c["eclat"]["mining_duration_median_sec"],
            "kmeansK": km_c.get("selected_k"),
            "silhouette": km_c.get("selection_metrics", {}).get("silhouette_score"),
            "heldOutEligible": fe_sc["datasets"]["basketiq_synthetic"]["denominators"]["eligible_multi_item_baskets"],
            "popularityHR5": b_c_pop["overall_metrics"]["hit_rate_at_5"],
            "traditionalHR5": b_c_trad["overall_metrics"]["hit_rate_at_5"],
            "enhancedBalancedHR5": b_c_enh["overall_metrics"]["hit_rate_at_5"],
            "assocStabilityHR5": b_c_as["overall_metrics"]["hit_rate_at_5"],
            "traditionalNDCG5": b_c_trad["overall_metrics"]["ndcg_at_5"],
            "enhancedBalancedNDCG5": b_c_enh["overall_metrics"]["ndcg_at_5"],
            "availabilityRate": b_c_trad["recommendation_availability_rate"],
            "traditionalMarginPct": b_c_trad["catalog_and_business_metrics_top5"]["mean_estimated_gross_margin_pct"],
            "enhancedMarginPct": b_c_enh["catalog_and_business_metrics_top5"]["mean_estimated_gross_margin_pct"],
            "traditionalNovelty": b_c_trad["catalog_and_business_metrics_top5"]["mean_novelty_score"],
            "enhancedNovelty": b_c_enh["catalog_and_business_metrics_top5"]["mean_novelty_score"],
            "pValueEnhVsTradHR5": stats_sc["paired_comparisons"][0]["two_sided_cluster_p_value"],
            "scientificInterpretation": (
                "Full 6-signal Indian grocery simulation: Enhanced Balanced achieves +5.34% HR@5 (0.3027 vs 0.2873, p=0.057 NS), +1.46 pp synthetic margin proxy (p=0.0005), +3.15% novelty (p=0.0005), and Association+Stability reaches 0.3123 HR@5 (p=0.0005)."
            ),
        },
    ]

    doc = {
        "schema_version": "9.1.0",
        "methodologicalWarning": (
            "Metrics are NEVER pooled into a single fake average across datasets because SKU sparsity (30 vs 180 vs 4,723 SKUs), basket sizes (5 vs 25 items), currencies (GBP vs INR), and attribute availability differ fundamentally."
        ),
        "datasets": datasets,
    }
    (PHASE9_EXT_DIR / "cross_dataset_comparison.json").write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return doc


if __name__ == "__main__":
    out = build_cross_dataset_comparison()
    print(json.dumps({"cross_dataset_count": len(out["datasets"]), "datasets": [d["datasetId"] for d in out["datasets"]]}, indent=2))
