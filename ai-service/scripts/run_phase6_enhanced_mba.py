"""
Reproducible Offline Runner for Phase 6 Enhanced Market Basket Analysis & BVS Engine.
- Verifies all exact mathematical unit fixtures before running data pipelines.
- Fits sub-train (6,096) validation/ablation/sensitivity strictly with zero future leakage.
- Generates versioned 6.0.0 JSON artifacts for basketiq_synthetic (7,620 training orders)
  and legacy_instacart (225 training orders), leaving held-out test splits untouched.
- Benchmarks cold-start and warmed runtime inference latencies.
"""

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

AI_SERVICE_DIR = Path(__file__).resolve().parent.parent
if str(AI_SERVICE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_SERVICE_DIR))

from enhanced_mba.artifacts import save_phase6_artifacts
from enhanced_mba.association_strength import compute_association_strength, fit_association_strength_params
from enhanced_mba.config import (
    COMPONENT_KEYS,
    DEFAULT_CATALOGUE_PATH,
    DEFAULT_PHASE4_ARTIFACT_ROOT,
    DEFAULT_PHASE5_ARTIFACT_ROOT,
    DEFAULT_PHASE6_ARTIFACT_ROOT,
    EnhancedMBAConfig,
    WEIGHT_PROFILES,
)
from enhanced_mba.evaluation import run_synthetic_subvalidation_suite
from enhanced_mba.novelty import fit_novelty_catalog
from enhanced_mba.profitability import (
    compute_profitability_score,
    fit_profitability_normalization_params,
)
from enhanced_mba.service import EnhancedMBAService
from enhanced_mba.stability import compute_dataset_rule_stability
from enhanced_mba.validation import (
    validate_bvs_fixture,
    validate_novelty_fixture,
    validate_profitability_fixture,
    validate_stability_fixture,
)
from intelligence.loader import load_training_intelligence_data


def _load_catalogue() -> Dict[str, Any]:
    raw = json.loads(DEFAULT_CATALOGUE_PATH.read_text(encoding="utf-8"))
    products = raw.get("products", [])
    by_cid = {f"basketiq:{p['sku']}": p for p in products if p.get("sku")}
    return {"products": products, "by_cid": by_cid, "raw": raw}


def run_all() -> Dict[str, Any]:
    fixtures = {
        "bvs_exact": validate_bvs_fixture(),
        "profitability_exact": validate_profitability_fixture(),
        "stability_exact": validate_stability_fixture(),
        "novelty_exact": validate_novelty_fixture(),
    }
    print("[Phase 6] Mathematical fixtures verified:", json.dumps(fixtures, indent=2))

    cat = _load_catalogue()
    cfg = EnhancedMBAConfig()

    summaries: Dict[str, Any] = {}

    for ds in ("basketiq_synthetic", "legacy_instacart"):
        t0 = time.perf_counter()
        data = load_training_intelligence_data(ds)
        p4_rules_path = DEFAULT_PHASE4_ARTIFACT_ROOT / ds / "fp_growth" / "association_rules.json"
        p4_meta_path = DEFAULT_PHASE4_ARTIFACT_ROOT / ds / "fp_growth" / "model_metadata.json"
        p5_meta_path = DEFAULT_PHASE5_ARTIFACT_ROOT / ds / "model_metadata.json"
        p5_temp_prod_path = DEFAULT_PHASE5_ARTIFACT_ROOT / ds / "temporal_product_affinity.json"
        p5_temp_rule_path = DEFAULT_PHASE5_ARTIFACT_ROOT / ds / "temporal_rule_contexts.json"

        rules = json.loads(p4_rules_path.read_text(encoding="utf-8")).get("rules", [])
        p4_meta = json.loads(p4_meta_path.read_text(encoding="utf-8"))
        p5_meta = json.loads(p5_meta_path.read_text(encoding="utf-8"))
        p5_temp_prod = json.loads(p5_temp_prod_path.read_text(encoding="utf-8"))
        p5_temp_rule = json.loads(p5_temp_rule_path.read_text(encoding="utf-8"))

        is_synth = ds == "basketiq_synthetic"
        cat_by_cid = cat["by_cid"] if is_synth else {}
        cat_list = cat["products"] if is_synth else []

        assoc_norm = fit_association_strength_params(rules)
        prof_norm = fit_profitability_normalization_params(cat_list) if cat_list else {}
        norm_params = {"association_strength": assoc_norm, "profitability": prof_norm}

        assoc_scores = [compute_association_strength(r, assoc_norm, cfg) for r in rules]

        prof_entries: List[Dict[str, Any]] = []
        if cat_list:
            for item in cat_list:
                sku = str(item["sku"])
                ps = compute_profitability_score(
                    selling_price=item.get("price"),
                    cost_price=item.get("costPrice"),
                    cost_price_source=item.get("costPriceSource"),
                    norm_params=prof_norm,
                    config=cfg,
                )
                prof_entries.append({
                    "canonical_product_id": f"basketiq:{sku}",
                    "sku": sku,
                    "product_name": item.get("name"),
                    "category_slug": item.get("categorySlug"),
                    **ps,
                })

        stability_res = compute_dataset_rule_stability(
            dataset_id=ds,
            orders_df=data.orders_df,
            items_df=data.items_df,
            rules=rules,
            has_calendar_dates=data.has_calendar_dates,
            config=cfg,
        )
        stability_summary = {
            "available": bool(stability_res.get("available")),
            "reason": stability_res.get("reason"),
            "window_policy": stability_res.get("window_policy"),
            "total_windows": stability_res.get("total_windows", 0),
            "window_sizes": stability_res.get("window_sizes", []),
            "rules_with_sufficient_stability_evidence": int(stability_res.get("rules_with_valid_stability", 0)),
            "total_rules": len(rules),
        }
        stability_res["summary"] = stability_summary
        novelty_res = fit_novelty_catalog(
            items_df=data.items_df,
            total_transactions=data.total_training_transactions,
            catalogue_product_ids=list(cat_by_cid.keys()) if cat_by_cid else None,
            config=cfg,
        )

        # Validation / Ablation / Sensitivity strictly inside training split
        if is_synth:
            eval_bundle = run_synthetic_subvalidation_suite(data, cat_by_cid, cat_list)
            val_payload = eval_bundle["validation_payload"]
            ablation_payload = eval_bundle["ablation_payload"]
            sensitivity_payload = eval_bundle["sensitivity_payload"]
        else:
            note = (
                "Legacy Instacart Dataset A (225 training transactions) lacks customer timestamps and unit cost prices; "
                "chronological sub-validation is therefore not applicable here."
            )
            val_payload = {"validation_scope": "NOT_APPLICABLE_MISSING_TIMESTAMPS_AND_SMALL_N", "note": note}
            ablation_payload = {"validation_scope": "NOT_APPLICABLE_MISSING_TIMESTAMPS_AND_SMALL_N", "note": note}
            sensitivity_payload = {"validation_scope": "NOT_APPLICABLE_MISSING_TIMESTAMPS_AND_SMALL_N", "note": note}

        scoring_config_payload = {
            "weight_profiles": {
                k: {
                    **v.as_dict(),
                    "description": v.description,
                    "config_hash": v.config_hash(),
                    "is_calibrated_finding": v.is_calibrated_finding,
                }
                for k, v in WEIGHT_PROFILES.items()
            },
            "hyperparameters": cfg.model_dump(),
            "methodology_note": (
                "Initial weight profiles represent interpretable multi-objective assumptions subject to sensitivity analysis; "
                "when optional components are unavailable, active component weights are proportionally renormalized."
            ),
        }

        normalization_payload = {
            "fitted_on": f"FULL_TRAINING_SPLIT ({data.total_training_transactions} transactions)",
            "parameters": norm_params,
        }

        association_strength_payload = {
            "rule_count": len(assoc_scores),
            "sub_weights": {
                "support": cfg.assoc_alpha_support,
                "confidence": cfg.assoc_beta_confidence,
                "lift": cfg.assoc_gamma_lift,
            },
            "rules": assoc_scores,
        }

        profitability_payload = {
            "provenance": "SYNTHETIC_DEMO" if is_synth else "UNAVAILABLE",
            "available_count": sum(1 for e in prof_entries if e.get("available")),
            "total_catalogue_items": len(prof_entries),
            "admin_only_restriction": "Never expose cost_price or gross profit metrics on public customer endpoints.",
            "products": prof_entries,
        }

        temporal_meta_payload = {
            "available_product_affinities": len(p5_temp_prod.get("product_affinities", [])),
            "available_rule_contexts": len(p5_temp_rule.get("rules", [])),
            "has_calendar_dates": data.has_calendar_dates,
            "transform": "f(r) = r / (r + 1) centering independence r=1.0 at 0.50",
        }

        avail_payload = {
            "components": {
                "A_association_strength": {"available": len(rules) > 0, "rule_count": len(rules)},
                "R_customer_relevance": {
                    "available_for_known_customers": bool(is_synth),
                    "cold_start_policy": "Explicitly unavailable -> renormalized over remaining components",
                },
                "P_profitability": {
                    "available": bool(is_synth),
                    "provenance": "SYNTHETIC_DEMO" if is_synth else "UNAVAILABLE",
                },
                "S_stability": {
                    "available": bool(stability_res["summary"]["available"]),
                    "supported_rules": stability_res["summary"].get("rules_with_sufficient_stability_evidence", 0),
                    "total_rules": stability_res["summary"].get("total_rules", len(rules)),
                },
                "N_novelty": {
                    "available": True,
                    "reliable_items": sum(1 for v in novelty_res["by_product_id"].values() if v.get("reliable_evidence")),
                    "vocabulary_size": novelty_res["vocabulary_size"],
                },
                "T_temporal_relevance": {
                    "available_with_context": len(p5_temp_prod.get("product_affinities", [])) > 0,
                    "product_context_entries": len(p5_temp_prod.get("product_affinities", [])),
                },
            }
        }

        prov_meta = {
            "is_synthetic": is_synth,
            "provenance": data.provenance,
            "input_dataset_hash": data.input_dataset_hash,
            "training_split_hash": data.training_split_hash,
            "phase4_rule_count": len(rules),
            "phase4_min_support": p4_meta.get("min_support_threshold"),
            "phase5_training_customers": p5_meta.get("total_training_customers"),
            "total_training_transactions": data.total_training_transactions,
            "test_transactions_excluded": data.test_transactions_excluded,
        }

        duration = time.perf_counter() - t0
        save_phase6_artifacts(
            dataset_id=ds,
            provenance_meta=prov_meta,
            scoring_config_payload=scoring_config_payload,
            normalization_payload=normalization_payload,
            association_strength_payload=association_strength_payload,
            profitability_payload=profitability_payload,
            stability_payload=stability_res,
            novelty_payload=novelty_res,
            temporal_metadata_payload=temporal_meta_payload,
            component_availability_payload=avail_payload,
            validation_payload=val_payload,
            ablation_payload=ablation_payload,
            sensitivity_payload=sensitivity_payload,
            fixture_results=fixtures,
            latency_benchmarks={},
            duration_sec=duration,
        )

        # Benchmark runtime latency & persist updated model_metadata.json cleanly
        svc = EnhancedMBAService()
        bench = svc.benchmark_latency(ds, runs=30 if is_synth else 20)
        save_phase6_artifacts(
            dataset_id=ds,
            provenance_meta=prov_meta,
            scoring_config_payload=scoring_config_payload,
            normalization_payload=normalization_payload,
            association_strength_payload=association_strength_payload,
            profitability_payload=profitability_payload,
            stability_payload=stability_res,
            novelty_payload=novelty_res,
            temporal_metadata_payload=temporal_meta_payload,
            component_availability_payload=avail_payload,
            validation_payload=val_payload,
            ablation_payload=ablation_payload,
            sensitivity_payload=sensitivity_payload,
            fixture_results=fixtures,
            latency_benchmarks=bench,
            duration_sec=time.perf_counter() - t0,
        )

        summaries[ds] = {
            "duration_sec": round(time.perf_counter() - t0, 3),
            "latency": bench,
            "stability_summary": stability_res["summary"],
        }
        if is_synth:
            summaries[ds]["validation_snapshot"] = {
                supp_k: {
                    "subtrain_rules": supp_v["subtrain_rule_count"],
                    "trad_avail": supp_v["traditional_mba"]["recommendation_availability_rate"],
                    "trad_hr5": supp_v["traditional_mba"]["overall_metrics"]["hit_rate_at_5"],
                    "trad_cond_hr5": supp_v["traditional_mba"]["conditional_on_recommendation_metrics"]["hit_rate_at_5"],
                    "enh_hr5": supp_v["enhanced_mba_balanced"]["overall_metrics"]["hit_rate_at_5"],
                    "enh_cond_hr5": supp_v["enhanced_mba_balanced"]["conditional_on_recommendation_metrics"]["hit_rate_at_5"],
                    "trad_margin": supp_v["traditional_mba"]["catalog_and_business_metrics_top5"]["mean_estimated_gross_margin_pct"],
                    "enh_margin": supp_v["enhanced_mba_balanced"]["catalog_and_business_metrics_top5"]["mean_estimated_gross_margin_pct"],
                    "rerank_rate": supp_v["enhanced_mba_balanced"]["catalog_and_business_metrics_top5"]["top5_rerank_rate_vs_traditional"],
                }
                for supp_k, supp_v in val_payload["by_min_support"].items()
            }

    print("[Phase 6] Pipeline complete:", json.dumps(summaries, indent=2))
    return summaries


if __name__ == "__main__":
    run_all()
