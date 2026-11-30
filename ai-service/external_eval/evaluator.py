"""Frozen single-shot held-out test evaluator & statistical uncertainty suite for UCI Online Retail II (Phase 9.1)."""

from __future__ import annotations

import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from enhanced_mba.association_strength import compute_association_strength, fit_association_strength_params
from enhanced_mba.candidates import generate_eligible_candidates
from enhanced_mba.config import BVSWeightProfile, COMPONENT_KEYS, EnhancedMBAConfig, WEIGHT_PROFILES
from enhanced_mba.customer_relevance import compute_customer_relevance
from enhanced_mba.evaluation import _make_ablation_profile
from enhanced_mba.novelty import compute_novelty_score
from enhanced_mba.profitability import compute_profitability_score
from enhanced_mba.scoring import compute_composite_bvs
from enhanced_mba.temporal_relevance import compute_temporal_relevance_score
from research_eval.metrics import aggregate_corpus_metrics, compute_context_ranking_metrics
from research_eval.statistics import compute_customer_cluster_bootstrap_ci, paired_customer_cluster_comparison

from .config import (
    BOOTSTRAP_REPLICATES,
    DATA_PROCESSED_DIR,
    DATASET_ID,
    DEFAULT_RANDOM_SEED,
    EVAL_TOP_KS,
    EXPERIMENT_ID,
    PHASE4_EXT_DIR,
    PHASE5_EXT_DIR,
    PHASE6_EXT_DIR,
    PHASE9_EXT_DIR,
)


def _save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _score_variant(
    cases: List[Dict[str, Any]],
    variant_name: str,
    mode: str,
    weight_profile: Optional[BVSWeightProfile],
    popularity_ranking: List[str],
    total_skus: int,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    per_ctx: List[Dict[str, Any]] = []
    comp_avail_counts = Counter()
    total_scored_candidates = 0
    weight_sums = Counter()
    reranked_count = 0

    for c in cases:
        if mode == "popularity":
            qset = set(c["query_basket"])
            ranked_ids = [p for p in popularity_ranking if p not in qset][:10]
            covered = bool(ranked_ids)
            m = compute_context_ranking_metrics(ranked_ids, [c["target_cpid"]], EVAL_TOP_KS)
            nov_list = []
            stab_list = []
            rel_list = []
            temp_list = []
            bvs_list = []
            reranked_flag = False
            top5_nov = None
        else:
            cands = c["candidates"]
            trad_sorted = sorted(
                cands,
                key=lambda x: (-float(x["rule"]["confidence"]), -float(x["rule"]["lift"]), -float(x["rule"]["support"]), x["cpid"]),
            )
            trad_top5 = [x["cpid"] for x in trad_sorted[:5]]

            if mode == "traditional_mba":
                chosen = trad_sorted
            else:
                scored_pairs: List[Tuple[float, Dict[str, Any]]] = []
                for cand in cands:
                    sc = cand["scores"]
                    bvs = compute_composite_bvs(sc, weight_profile)
                    total_scored_candidates += 1
                    avail_set = set(bvs.get("available_components", []))
                    for k in COMPONENT_KEYS:
                        if k in avail_set:
                            comp_avail_counts[k] += 1
                        weight_sums[k] += float(bvs["effective_weights"].get(k, 0.0))
                    cand_copy = dict(cand)
                    cand_copy["_bvs"] = bvs["bvs"]
                    cand_copy["_evidence_cov"] = bvs["evidence_coverage"]
                    scored_pairs.append((bvs["bvs"], cand_copy))

                scored_pairs.sort(
                    key=lambda p: (
                        -p[0],
                        -float(p[1]["rule"]["confidence"]),
                        -float(p[1]["rule"]["lift"]),
                        -float(p[1]["rule"]["support"]),
                        p[1]["cpid"],
                    )
                )
                chosen = [p[1] for p in scored_pairs]

            ranked_ids = [x["cpid"] for x in chosen[:10]]
            covered = bool(ranked_ids)
            reranked_flag = bool(covered and mode != "traditional_mba" and ranked_ids[:5] != trad_top5)
            if reranked_flag:
                reranked_count += 1

            m = compute_context_ranking_metrics(ranked_ids, [c["target_cpid"]], EVAL_TOP_KS)
            top5_items = chosen[:5]
            nov_list = [float(x["scores"]["novelty"]) for x in top5_items if x["scores"]["novelty"] is not None]
            stab_list = [float(x["scores"]["stability"]) for x in top5_items if x["scores"]["stability"] is not None]
            rel_list = [float(x["scores"]["customer_relevance"]) for x in top5_items if x["scores"]["customer_relevance"] is not None]
            temp_list = [float(x["scores"]["temporal_relevance"]) for x in top5_items if x["scores"]["temporal_relevance"] is not None]
            bvs_list = [float(x["_bvs"]) for x in top5_items if x.get("_bvs") is not None]
            top5_nov = float(np.mean(nov_list)) if nov_list else None

        per_ctx.append({
            "tx_id": c["tx_id"],
            "cluster_id": c["cluster_key"],
            "covered": covered,
            "metrics": m,
            "top5_skus": ranked_ids[:5],
            "top5_cats": [],
            "top5_margins": [],
            "top5_unit_profits": [],
            "top5_novelties": nov_list,
            "top5_stabilities": stab_list,
            "top5_relevances": rel_list,
            "top5_temporals": temp_list,
            "top5_bvs": bvs_list,
            "reranked_vs_trad_top5": reranked_flag,
            "novelty": top5_nov,
        })

    agg = aggregate_corpus_metrics(per_ctx, EVAL_TOP_KS, total_catalogue_skus=total_skus, total_catalogue_categories=1)
    # Explicitly keep unavailable fields null (no category taxonomy or wholesale cost prices)
    agg["catalog_and_business_metrics_top5"]["unique_recommended_categories"] = None
    agg["catalog_and_business_metrics_top5"]["category_coverage"] = None
    agg["catalog_and_business_metrics_top5"]["mean_estimated_gross_margin_pct"] = None
    agg["catalog_and_business_metrics_top5"]["mean_estimated_gross_profit_inr"] = None

    comp_availability = {}
    eff_weights_avg = {}
    if total_scored_candidates > 0:
        for k in COMPONENT_KEYS:
            rate = round(comp_avail_counts[k] / float(total_scored_candidates), 6)
            comp_availability[k] = {
                "available_rate": rate,
                "missing_rate": round(1.0 - rate, 6),
            }
            eff_weights_avg[k] = round(weight_sums[k] / float(total_scored_candidates), 6)

    agg["variant"] = variant_name
    agg["mode"] = mode
    agg["profitability_status"] = "UNAVAILABLE (no wholesale cost data in UCI Online Retail II)"
    agg["component_availability_rates"] = comp_availability
    agg["mean_effective_weights"] = eff_weights_avg
    return agg, per_ctx


def run_uci_held_out_evaluation() -> Dict[str, Any]:
    t0 = time.perf_counter()
    proto_path = PHASE9_EXT_DIR / "frozen_experimental_protocol.json"
    if not proto_path.exists():
        raise RuntimeError("Frozen experimental protocol missing! Freeze protocol before held-out evaluation.")
    proto = json.loads(proto_path.read_text(encoding="utf-8"))
    if proto.get("status") != "FROZEN_BEFORE_HELD_OUT_TEST_ACCESS":
        raise RuntimeError("Protocol not marked FROZEN_BEFORE_HELD_OUT_TEST_ACCESS.")

    split = json.loads((DATA_PROCESSED_DIR / "split_manifest.json").read_text(encoding="utf-8"))
    if split["training_split_hash"] != proto["pretest_leakage_audit"]["training_split_hash"]:
        raise RuntimeError("Training split hash mismatch against frozen protocol!")

    train_ids = set(split["train_transaction_ids"])
    test_ids = set(split["test_transaction_ids"])
    assert not (train_ids & test_ids)

    tx_df = pd.read_csv(
        DATA_PROCESSED_DIR / "cleaned_transactions.csv",
        dtype={"canonical_transaction_id": str, "canonical_product_id": str, "canonical_customer_id": str},
    )
    prod_df = pd.read_csv(DATA_PROCESSED_DIR / "product_catalogue.csv")
    total_skus = int(len(prod_df))
    sku_lookup = {str(r["canonical_product_id"]): str(r["stock_code"]) for _, r in prod_df.iterrows()}
    catalogue_by_cid = {
        str(r["canonical_product_id"]): {
            "sku": str(r["stock_code"]),
            "price": float(r["median_price_gbp"]),
            "cost_price": None,
            "cost_price_source": "UNAVAILABLE",
            "categorySlug": None,
        }
        for _, r in prod_df.iterrows()
    }

    # Load training-only Phase 4/5/6 artifacts
    pop_json = json.loads((PHASE6_EXT_DIR / "global_popularity.json").read_text(encoding="utf-8"))
    popularity_ranking = [str(p["canonicalProductId"]) for p in pop_json]

    prof_by_cid = {
        str(p["canonical_customer_id"]): p
        for p in json.loads((PHASE5_EXT_DIR / "customer_profiles.json").read_text(encoding="utf-8")).get("profiles", [])
    }
    rfm_df = pd.read_csv(PHASE5_EXT_DIR / "rfm_features.csv", dtype={"canonical_customer_id": str})
    rfm_by_cid = {str(r["canonical_customer_id"]): dict(r) for _, r in rfm_df.iterrows()}
    cust_prod_aff = json.loads((PHASE5_EXT_DIR / "customer_product_affinity.json").read_text(encoding="utf-8")).get("by_customer", {})
    seg_prod_aff = {
        k: v.get("product_penetration", {})
        for k, v in json.loads((PHASE5_EXT_DIR / "segment_product_affinity.json").read_text(encoding="utf-8")).get("rfm_segments", {}).items()
    }
    temp_prod = {
        f"{e['context_type']}:{e['context_value']}::{e['canonical_product_id']}": e
        for e in json.loads((PHASE5_EXT_DIR / "temporal_product_affinity.json").read_text(encoding="utf-8")).get("product_affinities", [])
    }
    temp_rule = {
        f"{e['context_key']}::{e['rule_id']}": e
        for e in json.loads((PHASE5_EXT_DIR / "temporal_rule_contexts.json").read_text(encoding="utf-8")).get("rules", [])
    }
    norm_params = json.loads((PHASE6_EXT_DIR / "normalization_parameters.json").read_text(encoding="utf-8"))
    novelty_catalog = json.loads((PHASE6_EXT_DIR / "novelty_catalog.json").read_text(encoding="utf-8"))

    rules_02 = json.loads((PHASE4_EXT_DIR / "fp_growth" / "association_rules.json").read_text(encoding="utf-8")).get("rules", [])
    rules_015 = json.loads((PHASE4_EXT_DIR / "min_support_0_015" / "fp_growth" / "association_rules.json").read_text(encoding="utf-8")).get("rules", [])
    stab_02 = json.loads((PHASE6_EXT_DIR / "rule_stability_0_02.json").read_text(encoding="utf-8"))
    stab_015 = json.loads((PHASE6_EXT_DIR / "rule_stability_0_015.json").read_text(encoding="utf-8"))

    # Slice strictly held-out test orders
    test_df = tx_df[tx_df["canonical_transaction_id"].isin(test_ids)].copy()
    test_df["canonical_customer_id"] = test_df["canonical_customer_id"].fillna("").astype(str)
    orders_df = (
        test_df.groupby("canonical_transaction_id", as_index=False)
        .agg(
            canonical_customer_id=("canonical_customer_id", "first"),
            has_customer_id=("has_customer_id", "max"),
            transaction_timestamp=("transaction_timestamp", "min"),
            shopping_period=("shopping_period", "first"),
        )
        .sort_values(["transaction_timestamp", "canonical_transaction_id"])
        .reset_index(drop=True)
    )
    tx_items_map = (
        test_df.groupby("canonical_transaction_id")["canonical_product_id"]
        .apply(lambda s: sorted(set(s.astype(str))))
        .to_dict()
    )

    cfg = EnhancedMBAConfig(dataset_id=DATASET_ID)

    def _build_cases(rules_list: List[Dict[str, Any]], stab_map: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        # Pre-index rules by antecedent item for rapid exact candidate matching on 7,904 baskets
        rules_by_item: Dict[str, List[Dict[str, Any]]] = {}
        for r in rules_list:
            for aid in r.get("antecedent", []):
                rules_by_item.setdefault(str(aid), []).append(r)

        assoc_norm = norm_params.get("association_strength") or fit_association_strength_params(rules_list)
        singletons = 0
        cold_ctx = 0
        guest_ctx = 0
        repeat_ctx = 0
        eval_idx = 0
        out_cases: List[Dict[str, Any]] = []

        for _, orow in orders_df.iterrows():
            tx_id = str(orow["canonical_transaction_id"])
            items = tx_items_map.get(tx_id, [])
            if len(items) < 2:
                singletons += 1
                continue

            held_idx = eval_idx % len(items)
            eval_idx += 1
            target_cpid = items[held_idx]
            query_basket = [it for i, it in enumerate(items) if i != held_idx]
            qset = set(query_basket)

            cid = str(orow["canonical_customer_id"] or "")
            has_cid = bool(orow["has_customer_id"] and cid)
            cluster_key = cid if has_cid else f"guest:{tx_id}"

            period = str(orow.get("shopping_period") or "")
            ctx_key = f"period:{period}" if period else None

            cust_prof = prof_by_cid.get(cid) if has_cid else None
            rfm_rec = rfm_by_cid.get(cid) if has_cid else None
            is_cold = not cust_prof or int(cust_prof.get("total_orders", 0)) <= 0
            if not has_cid:
                guest_ctx += 1
            if is_cold:
                cold_ctx += 1
            else:
                repeat_ctx += 1

            tier = "NO_HISTORY" if is_cold else ("ESTABLISHED_HISTORY" if int(cust_prof["total_orders"]) >= 5 else "LIMITED_HISTORY")
            p_aff_map = {
                a["canonical_product_id"]: {
                    "customer_order_frequency": float(a.get("customer_order_frequency", a.get("affinity_score", 0.0))),
                    "order_count": int(a.get("order_count", a.get("product_order_count", 0))),
                    **a,
                }
                for a in cust_prod_aff.get(cid, [])
            } if not is_cold else {}
            seg_name = rfm_rec.get("rfm_segment") if rfm_rec else None
            seg_pen = seg_prod_aff.get(seg_name, {}) if seg_name else {}
            max_seg_pen = max(seg_pen.values()) if seg_pen else 0.0

            # Pre-filter rules sharing at least one antecedent item, then call exact generate_eligible_candidates
            seen_rids = set()
            sub_rules = []
            for qb in query_basket:
                for mr in rules_by_item.get(qb, []):
                    rid = mr["rule_id"]
                    if rid not in seen_rids:
                        seen_rids.add(rid)
                        sub_rules.append(mr)

            cand_res = generate_eligible_candidates(basket_canonical_ids=query_basket, rules=sub_rules, dataset_id=DATASET_ID)
            scored_cands: List[Dict[str, Any]] = []
            for cand in cand_res["candidates"]:
                cpid = cand["canonical_product_id"]
                rule = cand["primary_rule"]
                cat_item = catalogue_by_cid.get(cpid, {})

                comp_a = compute_association_strength(rule, assoc_norm, cfg)
                comp_r = compute_customer_relevance(
                    canonical_product_id=cpid,
                    category_slug=None,
                    canonical_customer_id=None if is_cold else cid,
                    customer_profile=None if is_cold else cust_prof,
                    rfm_record=None if is_cold else rfm_rec,
                    prod_affinity_entry=p_aff_map.get(cpid),
                    cat_affinity_entry=None,
                    segment_penetration=float(seg_pen.get(cpid, 0.0)),
                    max_segment_penetration=max_seg_pen,
                    config=cfg,
                )
                comp_p = compute_profitability_score(
                    selling_price=cat_item.get("price"),
                    cost_price=None,
                    cost_price_source="UNAVAILABLE",
                    norm_params=norm_params.get("profitability"),
                    config=cfg,
                )
                comp_s = stab_map.get(rule["rule_id"]) or {"available": False, "score": None}
                comp_n = compute_novelty_score(
                    canonical_product_id=cpid,
                    novelty_catalog=novelty_catalog,
                    customer_history_tier=tier,
                    prod_affinity_entry=p_aff_map.get(cpid),
                    config=cfg,
                )
                comp_t = compute_temporal_relevance_score(
                    canonical_product_id=cpid,
                    rule_id=rule["rule_id"],
                    context_key=ctx_key,
                    temporal_product_entries=temp_prod,
                    temporal_rule_entries=temp_rule,
                )
                scored_cands.append({
                    "cpid": cpid,
                    "sku": sku_lookup.get(cpid, cpid),
                    "rule": rule,
                    "scores": {
                        "association_strength": comp_a.get("score"),
                        "customer_relevance": comp_r.get("score"),
                        "profitability": comp_p.get("score"),
                        "stability": comp_s.get("score"),
                        "novelty": comp_n.get("score"),
                        "temporal_relevance": comp_t.get("score"),
                    },
                })

            out_cases.append({
                "tx_id": tx_id,
                "cluster_key": cluster_key,
                "query_basket": query_basket,
                "target_cpid": target_cpid,
                "candidates": scored_cands,
            })

        denom = {
            "total_held_out_baskets": int(len(orders_df)),
            "excluded_singleton_baskets": singletons,
            "eligible_multi_item_baskets": int(len(out_cases)),
            "masked_targets_per_basket": 1,
            "guest_unidentified_customer_contexts": guest_ctx,
            "cold_start_contexts": cold_ctx,
            "repeat_customer_contexts": repeat_ctx,
            "unique_evaluation_clusters": int(len({c["cluster_key"] for c in out_cases})),
        }
        return out_cases, denom

    cases_02, denom = _build_cases(rules_02, stab_02)
    cases_015, _ = _build_cases(rules_015, stab_015)

    assoc_stab_prof = _make_ablation_profile("A_plus_S", {"association_strength": 0.30, "stability": 0.10})
    specs = [
        ("popularity_baseline", "popularity", None, cases_02),
        ("traditional_0.02", "traditional_mba", None, cases_02),
        ("enhanced_balanced_0.02", "enhanced_mba", WEIGHT_PROFILES["balanced"], cases_02),
        ("association_plus_stability_0.02", "enhanced_mba", assoc_stab_prof, cases_02),
        ("traditional_0.015", "traditional_mba", None, cases_015),
        ("enhanced_balanced_0.015", "enhanced_mba", WEIGHT_PROFILES["balanced"], cases_015),
        ("enhanced_relevance_0.015", "enhanced_mba", WEIGHT_PROFILES["relevance_oriented"], cases_015),
        ("enhanced_discovery_0.015", "enhanced_mba", WEIGHT_PROFILES["discovery_oriented"], cases_015),
        ("association_plus_stability_0.015", "enhanced_mba", assoc_stab_prof, cases_015),
    ]

    baselines: List[Dict[str, Any]] = []
    ctx_map: Dict[str, List[Dict[str, Any]]] = {}
    for vname, mode, prof, cs in specs:
        res_v, ctx_v = _score_variant(cs, vname, mode, prof, popularity_ranking, total_skus)
        baselines.append(res_v)
        ctx_map[vname] = ctx_v

    # Cluster-bootstrap CIs & paired significance tests
    cluster_ids = [r["cluster_id"] for r in ctx_map["traditional_0.015"]]
    ci_95: Dict[str, Any] = {}
    for vname in (
        "popularity_baseline",
        "traditional_0.02",
        "enhanced_balanced_0.02",
        "traditional_0.015",
        "enhanced_balanced_0.015",
        "enhanced_relevance_0.015",
        "enhanced_discovery_0.015",
        "association_plus_stability_0.015",
    ):
        rows_v = ctx_map[vname]
        ci_95[vname] = {
            "hit_rate_at_5": compute_customer_cluster_bootstrap_ci(
                cluster_ids, [r["metrics"]["hit_rate_at_5"] for r in rows_v], seed=DEFAULT_RANDOM_SEED, n_boot=BOOTSTRAP_REPLICATES
            ),
            "ndcg_at_5": compute_customer_cluster_bootstrap_ci(
                cluster_ids, [r["metrics"]["ndcg_at_5"] for r in rows_v], seed=DEFAULT_RANDOM_SEED, n_boot=BOOTSTRAP_REPLICATES
            ),
            "mrr": compute_customer_cluster_bootstrap_ci(
                cluster_ids, [r["metrics"]["mrr"] for r in rows_v], seed=DEFAULT_RANDOM_SEED, n_boot=BOOTSTRAP_REPLICATES
            ),
        }

    paired_comparisons = [
        paired_customer_cluster_comparison(
            cluster_ids,
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["traditional_0.015"]],
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["enhanced_balanced_0.015"]],
            label_a="traditional_0.015",
            label_b="enhanced_balanced_0.015",
            metric_name="HitRate@5 (min_supp=0.015)",
            seed=DEFAULT_RANDOM_SEED,
            n_boot=BOOTSTRAP_REPLICATES,
        ),
        paired_customer_cluster_comparison(
            cluster_ids,
            [r["metrics"]["ndcg_at_5"] for r in ctx_map["traditional_0.015"]],
            [r["metrics"]["ndcg_at_5"] for r in ctx_map["enhanced_balanced_0.015"]],
            label_a="traditional_0.015",
            label_b="enhanced_balanced_0.015",
            metric_name="NDCG@5 (min_supp=0.015)",
            seed=DEFAULT_RANDOM_SEED,
            n_boot=BOOTSTRAP_REPLICATES,
        ),
        paired_customer_cluster_comparison(
            cluster_ids,
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["traditional_0.015"]],
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["enhanced_relevance_0.015"]],
            label_a="traditional_0.015",
            label_b="enhanced_relevance_0.015",
            metric_name="HitRate@5 (min_supp=0.015)",
            seed=DEFAULT_RANDOM_SEED,
            n_boot=BOOTSTRAP_REPLICATES,
        ),
        paired_customer_cluster_comparison(
            cluster_ids,
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["traditional_0.015"]],
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["association_plus_stability_0.015"]],
            label_a="traditional_0.015",
            label_b="association_plus_stability_0.015",
            metric_name="HitRate@5 (min_supp=0.015)",
            seed=DEFAULT_RANDOM_SEED,
            n_boot=BOOTSTRAP_REPLICATES,
        ),
        paired_customer_cluster_comparison(
            cluster_ids,
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["traditional_0.02"]],
            [r["metrics"]["hit_rate_at_5"] for r in ctx_map["traditional_0.015"]],
            label_a="traditional_0.02",
            label_b="traditional_0.015",
            metric_name="HitRate@5 (Threshold 0.015 vs 0.02)",
            seed=DEFAULT_RANDOM_SEED,
            n_boot=BOOTSTRAP_REPLICATES,
        ),
    ]

    # Covered-basket mean novelty comparison (0.015)
    cov_indices = [
        i for i, (a, b) in enumerate(zip(ctx_map["traditional_0.015"], ctx_map["enhanced_balanced_0.015"]))
        if a["covered"] and b["covered"] and a["novelty"] is not None and b["novelty"] is not None
    ]
    if cov_indices:
        paired_comparisons.append(
            paired_customer_cluster_comparison(
                [ctx_map["traditional_0.015"][i]["cluster_id"] for i in cov_indices],
                [ctx_map["traditional_0.015"][i]["novelty"] for i in cov_indices],
                [ctx_map["enhanced_balanced_0.015"][i]["novelty"] for i in cov_indices],
                label_a="traditional_0.015",
                label_b="enhanced_balanced_0.015",
                metric_name="Top-5 Mean Novelty (Covered Baskets)",
                seed=DEFAULT_RANDOM_SEED,
                n_boot=BOOTSTRAP_REPLICATES,
            )
        )

    final_doc = {
        "schema_version": "9.1.0",
        "experiment_id": EXPERIMENT_ID,
        "dataset_id": DATASET_ID,
        "frozen_configuration_hash": proto["frozen_configuration_hash"],
        "executed_at_utc": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(time.perf_counter() - t0, 2),
        "currency": "GBP",
        "profitability_status": "UNAVAILABLE (no genuine wholesale cost data in UCI Online Retail II; weights renormalized across [A, R, S, N, T])",
        "denominators": denom,
        "baselines": baselines,
    }
    stats_doc = {
        "schema_version": "9.1.0",
        "experiment_id": EXPERIMENT_ID,
        "dataset_id": DATASET_ID,
        "seed": DEFAULT_RANDOM_SEED,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "confidence_intervals_95": ci_95,
        "paired_comparisons": paired_comparisons,
    }
    _save_json(PHASE9_EXT_DIR / "final_evaluation_results.json", final_doc)
    _save_json(PHASE9_EXT_DIR / "statistical_uncertainty_results.json", stats_doc)
    return {"final_evaluation": final_doc, "statistical_uncertainty": stats_doc}


if __name__ == "__main__":
    res = run_uci_held_out_evaluation()
    fe = res["final_evaluation"]
    print("DENOMINATORS:", json.dumps(fe["denominators"], indent=2))
    print("BASELINES:")
    for b in fe["baselines"]:
        om = b["overall_metrics"]
        cb = b["catalog_and_business_metrics_top5"]
        print(
            f"  {b['variant']:32s} | avail={b['recommendation_availability_rate']:.4f} | "
            f"HR@5={om['hit_rate_at_5']:.4f} | NDCG@5={om['ndcg_at_5']:.4f} | MRR={om['mrr']:.4f} | "
            f"cov={cb['sku_catalog_coverage']:.4f} | nov={cb.get('mean_novelty_score')}"
        )
    print("PAIRED TESTS:")
    for pt in res["statistical_uncertainty"]["paired_comparisons"]:
        print(
            f"  {pt['metric']} [{pt['challenger_b']} vs {pt['baseline_a']}]: "
            f"diff={pt['abs_diff_b_minus_a']:+.4f} ({pt['rel_diff_pct']}%), p={pt['two_sided_cluster_p_value']}"
        )
