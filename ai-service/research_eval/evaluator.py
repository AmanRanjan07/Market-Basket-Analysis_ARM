"""Single-shot frozen held-out test evaluator, ablation, weight sensitivity, statistical CIs & Pareto analysis."""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from enhanced_mba.artifacts import _atomic_write_json
from enhanced_mba.association_strength import compute_association_strength, fit_association_strength_params
from enhanced_mba.candidates import generate_eligible_candidates
from enhanced_mba.config import BVSWeightProfile, COMPONENT_KEYS, EnhancedMBAConfig, WEIGHT_PROFILES
from enhanced_mba.customer_relevance import compute_customer_relevance
from enhanced_mba.evaluation import _make_ablation_profile
from enhanced_mba.novelty import compute_novelty_score, fit_novelty_catalog
from enhanced_mba.profitability import compute_profitability_score, fit_profitability_normalization_params
from enhanced_mba.scoring import compute_composite_bvs
from enhanced_mba.stability import compute_dataset_rule_stability
from enhanced_mba.temporal_relevance import compute_temporal_relevance_score
from intelligence.config import DEFAULT_PROCESSED_ROOT, IntelligenceConfig
from intelligence.loader import _load_catalogue_maps, load_training_intelligence_data
from intelligence.temporal import compute_temporal_intelligence
from mining.association_rules import generate_association_rules
from mining.config import MiningConfig
from mining.encoding import encode_transactions
from mining.fp_growth import mine_frequent_itemsets_fpgrowth

from .config import (
    BOOTSTRAP_REPLICATES,
    BOOTSTRAP_SEED,
    CATALOGUE_PATH,
    DATA_PROCESSED_DIR,
    EVAL_TOP_KS,
    EXPERIMENT_ID,
    PHASE4_ARTIFACTS_DIR,
    PHASE5_ARTIFACTS_DIR,
    PHASE6_ARTIFACTS_DIR,
    PHASE9_ARTIFACTS_DIR,
    PROTOCOL_VERSION,
)
from .leakage_audit import sha256_file
from .metrics import aggregate_corpus_metrics, compute_context_ranking_metrics
from .statistics import compute_customer_cluster_bootstrap_ci, paired_customer_cluster_comparison


def _load_held_out_test_slice(dataset_id: str) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    """
    Load strictly held-out test transactions using split_manifest.json and verify zero
    train/test overlap plus chronological / customer-sequence boundaries.
    """
    folder = "basketiq_synthetic_clean" if dataset_id == "basketiq_synthetic" else "legacy_instacart_clean"
    pdir = DATA_PROCESSED_DIR / folder
    split_manifest = json.loads((pdir / "split_manifest.json").read_text(encoding="utf-8"))
    tx_df = pd.read_csv(pdir / "cleaned_transactions.csv", low_memory=False)

    train_ids = {str(x) for x in split_manifest.get("train_transaction_ids", [])}
    test_ids = {str(x) for x in split_manifest.get("test_transaction_ids", [])}
    if train_ids.intersection(test_ids):
        raise RuntimeError(f"Train/test ID overlap in {dataset_id}!")

    tx_df["canonical_transaction_id"] = tx_df["canonical_transaction_id"].astype(str)
    train_items = tx_df[tx_df["canonical_transaction_id"].isin(train_ids)].copy()
    test_items = tx_df[tx_df["canonical_transaction_id"].isin(test_ids)].copy()

    if dataset_id == "basketiq_synthetic":
        train_ts = pd.to_datetime(train_items["transaction_timestamp"], utc=True, errors="coerce")
        test_ts = pd.to_datetime(test_items["transaction_timestamp"], utc=True, errors="coerce")
        if not (train_ts.max() < test_ts.min()):
            raise RuntimeError("Chronological boundary violated between synthetic train and held-out test!")
        orders_df = (
            test_items.groupby("canonical_transaction_id", as_index=False)
            .agg(
                canonical_customer_id=("canonical_customer_id", "first"),
                transaction_timestamp=("transaction_timestamp", "first"),
                shopping_period=("time_of_day_period", "first"),
            )
        )
        orders_df["_ts_utc"] = pd.to_datetime(orders_df["transaction_timestamp"], utc=True, errors="coerce")
        orders_df = orders_df.sort_values(["_ts_utc", "canonical_transaction_id"]).reset_index(drop=True)
        boundary_info = {
            "train_max_timestamp_utc": train_ts.max().isoformat(),
            "test_min_timestamp_utc": test_ts.min().isoformat(),
            "strict_chronological_disjointness": True,
        }
    else:
        max_train_ord = train_items.groupby("canonical_customer_id")["order_sequence"].max().to_dict()
        min_test_ord = test_items.groupby("canonical_customer_id")["order_sequence"].min().to_dict()
        for cid, min_t in min_test_ord.items():
            if cid in max_train_ord and not (int(max_train_ord[cid]) < int(min_t)):
                raise RuntimeError(f"Per-customer sequence violation on legacy user {cid}")
        orders_df = (
            test_items.groupby("canonical_transaction_id", as_index=False)
            .agg(
                canonical_customer_id=("canonical_customer_id", "first"),
                order_sequence=("order_sequence", "first"),
                shopping_period=("time_of_day_period", "first"),
            )
            .sort_values(["canonical_customer_id", "order_sequence", "canonical_transaction_id"])
            .reset_index(drop=True)
        )
        boundary_info = {
            "per_customer_sequence_disjoint": True,
            "customers_with_sequence_check": len(min_test_ord),
        }

    return orders_df, test_items, boundary_info


def _build_training_state(dataset_id: str) -> Dict[str, Any]:
    """Load strictly training-fitted artifacts; mine 0.005 support on synthetic train split cleanly."""
    train_data = load_training_intelligence_data(dataset_id, processed_root=DEFAULT_PROCESSED_ROOT, catalogue_path=CATALOGUE_PATH)
    by_sku, _ = _load_catalogue_maps(CATALOGUE_PATH)
    catalogue_list = list(by_sku.values())
    catalogue_by_cid = {f"basketiq:{sku}": p for sku, p in by_sku.items()}

    # Training-derived product popularity ranking
    pop_counts = (
        train_data.items_df.groupby("canonical_product_id")["canonical_transaction_id"]
        .nunique()
        .sort_values(ascending=False)
    )
    popularity_ranking = list(pop_counts.index.astype(str))
    sku_lookup = {
        str(cpid): str(meta.get("sku") or cpid)
        for cpid, meta in (train_data.product_lookup or {}).items()
    }

    p5_dir = PHASE5_ARTIFACTS_DIR / dataset_id
    p6_dir = PHASE6_ARTIFACTS_DIR / dataset_id
    profiles = json.loads((p5_dir / "customer_profiles.json").read_text(encoding="utf-8")).get("profiles", [])
    rfm_records = json.loads((p5_dir / "rfm_segments.json").read_text(encoding="utf-8")).get("rfm_records", [])
    cust_prod_aff = json.loads((p5_dir / "customer_product_affinity.json").read_text(encoding="utf-8"))
    cust_cat_aff = json.loads((p5_dir / "customer_category_affinity.json").read_text(encoding="utf-8"))
    seg_prod_aff = json.loads((p5_dir / "segment_product_affinity.json").read_text(encoding="utf-8")).get("rfm_segments", {})

    novelty_catalog = json.loads((p6_dir / "product_novelty.json").read_text(encoding="utf-8"))
    norm_params = json.loads((p6_dir / "normalization_parameters.json").read_text(encoding="utf-8"))
    cfg = EnhancedMBAConfig(dataset_id=dataset_id)

    models_by_support: Dict[float, Dict[str, Any]] = {}
    if dataset_id == "basketiq_synthetic":
        # Support 0.01 comes directly from frozen Phase 4 / 5 / 6 artifacts
        rules_001 = json.loads((PHASE4_ARTIFACTS_DIR / dataset_id / "fp_growth" / "association_rules.json").read_text(encoding="utf-8")).get("rules", [])
        stab_001 = json.loads((p6_dir / "rule_stability.json").read_text(encoding="utf-8")).get("by_rule_id", {})
        temp_prod = {
            f"{e['context_type']}:{e['context_value']}::{e['canonical_product_id']}": e
            for e in json.loads((p5_dir / "temporal_product_affinity.json").read_text(encoding="utf-8")).get("entries", [])
        }
        temp_rule_001 = {
            f"{e['context_key']}::{e['rule_id']}": e
            for e in json.loads((p5_dir / "temporal_rule_contexts.json").read_text(encoding="utf-8")).get("rules", [])
        }
        models_by_support[0.01] = {
            "rules": rules_001,
            "assoc_norm": norm_params.get("association_strength", fit_association_strength_params(rules_001)),
            "stability_by_rule": stab_001,
            "temp_prod": temp_prod,
            "temp_rule": temp_rule_001,
        }

        # Support 0.005 freshly mined strictly inside 7,620 training orders cleanly (no test data!)
        grouped_train = (
            train_data.items_df.groupby("canonical_transaction_id")["canonical_product_id"]
            .apply(lambda s: tuple(sorted(set(s.astype(str)))))
            .tolist()
        )
        mcfg = MiningConfig(dataset_id=dataset_id, algorithm="fp_growth", min_support=0.005, min_confidence=0.20, min_lift=1.0)
        enc = encode_transactions(grouped_train)
        _, supp_counts, _ = mine_frequent_itemsets_fpgrowth(grouped_train, mcfg, encoded=enc)
        rules_0005, _ = generate_association_rules(
            support_counts=supp_counts,
            total_transactions=enc.total_transactions,
            config=mcfg,
            product_metadata=train_data.product_lookup,
            provenance=train_data.provenance,
        )
        stab_0005 = compute_dataset_rule_stability(
            dataset_id=dataset_id,
            orders_df=train_data.orders_df,
            items_df=train_data.items_df,
            rules=rules_0005,
            has_calendar_dates=True,
            config=cfg,
        )["by_rule_id"]
        import tempfile
        from enhanced_mba.artifacts import _atomic_write_json as _wjson
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            _wjson(tmp_root / dataset_id / "fp_growth" / "association_rules.json", {"rules": rules_0005})
            tp_0005 = compute_temporal_intelligence(train_data, IntelligenceConfig(dataset_id=dataset_id), phase4_artifact_root=tmp_root)
        models_by_support[0.005] = {
            "rules": rules_0005,
            "assoc_norm": fit_association_strength_params(rules_0005),
            "stability_by_rule": stab_0005,
            "temp_prod": temp_prod,
            "temp_rule": {
                f"{e['context_key']}::{e['rule_id']}": e
                for e in tp_0005.get("temporal_rule_contexts", {}).get("rules", [])
            },
        }
    else:
        rules_005 = json.loads((PHASE4_ARTIFACTS_DIR / dataset_id / "fp_growth" / "association_rules.json").read_text(encoding="utf-8")).get("rules", [])
        temp_prod = {
            f"{e['context_type']}:{e['context_value']}::{e['canonical_product_id']}": e
            for e in json.loads((p5_dir / "temporal_product_affinity.json").read_text(encoding="utf-8")).get("entries", [])
        }
        temp_rule_005 = {
            f"{e['context_key']}::{e['rule_id']}": e
            for e in json.loads((p5_dir / "temporal_rule_contexts.json").read_text(encoding="utf-8")).get("rules", [])
        }
        models_by_support[0.05] = {
            "rules": rules_005,
            "assoc_norm": norm_params.get("association_strength", fit_association_strength_params(rules_005)),
            "stability_by_rule": {},
            "temp_prod": temp_prod,
            "temp_rule": temp_rule_005,
        }

    return {
        "dataset_id": dataset_id,
        "train_data": train_data,
        "catalogue_by_cid": catalogue_by_cid,
        "catalogue_list": catalogue_list,
        "sku_lookup": sku_lookup,
        "popularity_ranking": popularity_ranking,
        "prof_by_cid": {p["canonical_customer_id"]: p for p in profiles},
        "rfm_by_cid": {r["canonical_customer_id"]: r for r in rfm_records},
        "cust_prod_aff": cust_prod_aff,
        "cust_cat_aff": cust_cat_aff,
        "seg_prod_aff": {k: (v.get("product_penetration") or {}) for k, v in seg_prod_aff.items()},
        "novelty_catalog": novelty_catalog,
        "prof_norm": norm_params.get("profitability", fit_profitability_normalization_params(catalogue_list)),
        "models_by_support": models_by_support,
        "config": cfg,
    }


def _prescore_test_baskets(
    dataset_id: str,
    orders_df: pd.DataFrame,
    items_df: pd.DataFrame,
    train_state: Dict[str, Any],
    min_support: float,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Build exact deterministic test contexts and pre-score identical candidates cleanly."""
    model = train_state["models_by_support"][min_support]
    cfg: EnhancedMBAConfig = train_state["config"]
    catalogue_by_cid = train_state["catalogue_by_cid"]
    prof_by_cid = train_state["prof_by_cid"]
    rfm_by_cid = train_state["rfm_by_cid"]
    cust_prod_aff = train_state["cust_prod_aff"]
    cust_cat_aff = train_state["cust_cat_aff"]
    seg_prod_aff = train_state["seg_prod_aff"]
    novelty_catalog = train_state["novelty_catalog"]
    prof_norm = train_state["prof_norm"]
    rules = model["rules"]
    assoc_norm = model["assoc_norm"]
    stability_by_rule = model["stability_by_rule"]
    temp_prod = model["temp_prod"]
    temp_rule = model["temp_rule"]

    tx_items_map: Dict[str, List[str]] = (
        items_df.groupby("canonical_transaction_id")["canonical_product_id"]
        .apply(lambda s: sorted(set(s.astype(str))))
        .to_dict()
    )

    total_test_baskets = len(orders_df)
    singleton_excluded = 0
    cold_start_contexts = 0
    repeat_customer_contexts = 0
    cases: List[Dict[str, Any]] = []
    eval_idx = 0

    for _, order_row in orders_df.iterrows():
        tx_id = str(order_row["canonical_transaction_id"])
        items = tx_items_map.get(tx_id, [])
        if len(items) < 2:
            singleton_excluded += 1
            continue

        held_idx = eval_idx % len(items)
        eval_idx += 1
        target_item = items[held_idx]
        query_basket = [it for i, it in enumerate(items) if i != held_idx]
        if target_item in query_basket:
            raise RuntimeError("Target leakage inside query_basket!")

        cust_id = str(order_row["canonical_customer_id"])
        period = str(order_row.get("shopping_period") or "")
        context_key = f"period:{period}" if period else None

        cust_prof = prof_by_cid.get(cust_id)
        rfm_rec = rfm_by_cid.get(cust_id)
        is_cold = not cust_prof or int(cust_prof.get("total_orders", 0)) <= 0
        if is_cold:
            cold_start_contexts += 1
        else:
            repeat_customer_contexts += 1

        tier = (
            "NO_HISTORY" if is_cold
            else ("ESTABLISHED_HISTORY" if int(cust_prof["total_orders"]) >= 5 else "LIMITED_HISTORY")
        )
        p_aff_map = {a["canonical_product_id"]: a for a in cust_prod_aff.get(cust_id, [])} if not is_cold else {}
        c_aff_map = {a["category_slug"]: a for a in cust_cat_aff.get(cust_id, [])} if not is_cold else {}
        seg_name = rfm_rec.get("rfm_segment") if rfm_rec else None
        seg_pen = seg_prod_aff.get(seg_name, {}) if seg_name else {}
        max_seg_pen = max(seg_pen.values()) if seg_pen else 0.0

        cand_res = generate_eligible_candidates(
            basket_canonical_ids=query_basket,
            rules=rules,
            dataset_id=dataset_id,
        )
        scored_cands: List[Dict[str, Any]] = []
        for cand in cand_res["candidates"]:
            cpid = cand["canonical_product_id"]
            rule = cand["primary_rule"]
            cat_item = catalogue_by_cid.get(cpid, {})
            c_slug = cat_item.get("categorySlug") or cat_item.get("category_slug")

            comp_a = compute_association_strength(rule, assoc_norm, cfg)
            comp_r = compute_customer_relevance(
                canonical_product_id=cpid,
                category_slug=c_slug,
                canonical_customer_id=None if is_cold else cust_id,
                customer_profile=None if is_cold else cust_prof,
                rfm_record=None if is_cold else rfm_rec,
                prod_affinity_entry=p_aff_map.get(cpid),
                cat_affinity_entry=c_aff_map.get(c_slug) if c_slug else None,
                segment_penetration=float(seg_pen.get(cpid, 0.0)),
                max_segment_penetration=max_seg_pen,
                config=cfg,
            )
            comp_p = compute_profitability_score(
                selling_price=cat_item.get("price"),
                cost_price=cat_item.get("cost_price") if "cost_price" in cat_item else cat_item.get("costPrice"),
                cost_price_source=cat_item.get("cost_price_source") or cat_item.get("costPriceSource"),
                norm_params=prof_norm,
                config=cfg,
            )
            comp_s = stability_by_rule.get(rule["rule_id"]) or {"available": False, "score": None}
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
                context_key=context_key,
                temporal_product_entries=temp_prod,
                temporal_rule_entries=temp_rule,
            )
            scored_cands.append({
                "cpid": cpid,
                "sku": cand["sku"] or train_state["sku_lookup"].get(cpid, cpid),
                "category_slug": c_slug,
                "rule": rule,
                "scores": {
                    "association_strength": comp_a.get("score"),
                    "customer_relevance": comp_r.get("score"),
                    "profitability": comp_p.get("score"),
                    "stability": comp_s.get("score"),
                    "novelty": comp_n.get("score"),
                    "temporal_relevance": comp_t.get("score"),
                },
                "margin_pct": comp_p.get("estimated_gross_margin_pct"),
                "unit_profit_inr": comp_p.get("unit_gross_profit"),
            })

        cases.append({
            "tx_id": tx_id,
            "customer_id": cust_id,
            "query_basket": query_basket,
            "target_cpid": target_item,
            "is_cold_customer": is_cold,
            "candidates": scored_cands,
        })

    denominators = {
        "total_held_out_baskets": total_test_baskets,
        "excluded_singleton_baskets": singleton_excluded,
        "eligible_multi_item_baskets": len(cases),
        "masked_targets_per_basket": 1,
        "total_evaluation_contexts": len(cases),
        "cold_start_contexts": cold_start_contexts,
        "repeat_customer_contexts": repeat_customer_contexts,
    }
    return cases, denominators


def _score_variant_with_contexts(
    cases: List[Dict[str, Any]],
    variant_name: str,
    mode: str,
    weight_profile: Optional[BVSWeightProfile],
    *,
    train_state: Dict[str, Any],
    total_catalogue_skus: int,
    total_catalogue_categories: int,
    traditional_topk_by_tx: Optional[Dict[str, List[str]]] = None,
) -> Tuple[Dict[str, Any], Dict[str, List[str]], List[Dict[str, Any]]]:
    rows: List[Dict[str, Any]] = []
    topk_map: Dict[str, List[str]] = {}
    popularity_ranking = train_state["popularity_ranking"]
    catalogue_by_cid = train_state["catalogue_by_cid"]
    sku_lookup = train_state["sku_lookup"]
    novelty_items = train_state["novelty_catalog"].get("items", {})

    for case in cases:
        target = case["target_cpid"]
        query_set = set(case["query_basket"])

        if mode == "popularity":
            ranked_cpids = [cid for cid in popularity_ranking if cid not in query_set][:10]
            covered = len(ranked_cpids) > 0
            top5_skus = [sku_lookup.get(cid, cid) for cid in ranked_cpids[:5]]
            top5_cats = [catalogue_by_cid.get(cid, {}).get("categorySlug") for cid in ranked_cpids[:5] if catalogue_by_cid.get(cid, {}).get("categorySlug")]
            top5_margins = []
            top5_profits = []
            for cid in ranked_cpids[:5]:
                cat_it = catalogue_by_cid.get(cid, {})
                pr = cat_it.get("price")
                cp = cat_it.get("costPrice") or cat_it.get("cost_price")
                if pr and cp and float(pr) > 0:
                    up = float(pr) - float(cp)
                    top5_profits.append(up)
                    top5_margins.append((up / float(pr)) * 100.0)
            top5_novs = [float(novelty_items[cid]["global_novelty_norm"]) for cid in ranked_cpids[:5] if cid in novelty_items]
            top5_stabs: List[float] = []
            top5_relevs: List[float] = []
            top5_temps: List[float] = []
            top5_bvs: List[float] = []
            reranked_vs_trad = False
        else:
            cands = case["candidates"]
            covered = len(cands) > 0
            if not covered:
                ranked_cpids = []
                top5_skus = []
                top5_cats = []
                top5_margins = []
                top5_profits = []
                top5_novs = []
                top5_stabs = []
                top5_relevs = []
                top5_temps = []
                top5_bvs = []
                reranked_vs_trad = False
            else:
                if mode == "traditional_mba":
                    ranked = sorted(
                        cands,
                        key=lambda c: (-float(c["rule"]["confidence"]), -float(c["rule"]["lift"]), -float(c["rule"]["support"]), c["cpid"]),
                    )
                    ranked_scores = [None] * len(ranked)
                else:
                    pairs = []
                    for c in cands:
                        bvs_res = compute_composite_bvs(c["scores"], weight_profile, require_association_strength=True)
                        bvs_val = bvs_res["bvs"] if bvs_res["bvs"] is not None else -1.0
                        pairs.append((c, bvs_val))
                    pairs.sort(
                        key=lambda p: (-p[1], -float(p[0]["rule"]["confidence"]), -int(p[0]["rule"].get("combined_support_count", 0)), p[0]["cpid"])
                    )
                    ranked = [p[0] for p in pairs]
                    ranked_scores = [p[1] for p in pairs]

                ranked_cpids = [c["cpid"] for c in ranked]
                top5 = ranked[:5]
                top5_skus = [c["sku"] for c in top5]
                top5_cats = [c["category_slug"] for c in top5 if c.get("category_slug")]
                top5_margins = [float(c["margin_pct"]) for c in top5 if c.get("margin_pct") is not None]
                top5_profits = [float(c["unit_profit_inr"]) for c in top5 if c.get("unit_profit_inr") is not None]
                top5_novs = [float(c["scores"]["novelty"]) for c in top5 if c["scores"].get("novelty") is not None]
                top5_stabs = [float(c["scores"]["stability"]) for c in top5 if c["scores"].get("stability") is not None]
                top5_relevs = [float(c["scores"]["customer_relevance"]) for c in top5 if c["scores"].get("customer_relevance") is not None]
                top5_temps = [float(c["scores"]["temporal_relevance"]) for c in top5 if c["scores"].get("temporal_relevance") is not None]
                top5_bvs = [float(ranked_scores[i]) for i in range(len(top5)) if ranked_scores[i] is not None and ranked_scores[i] >= 0.0]
                reranked_vs_trad = bool(
                    traditional_topk_by_tx is not None
                    and case["tx_id"] in traditional_topk_by_tx
                    and ranked_cpids[:5] != traditional_topk_by_tx[case["tx_id"]]
                )

        topk_map[case["tx_id"]] = ranked_cpids[:5]
        ctx_metrics = compute_context_ranking_metrics(ranked_cpids, [target], k_values=EVAL_TOP_KS)
        rows.append({
            "tx_id": case["tx_id"],
            "customer_id": case["customer_id"],
            "covered": covered,
            "metrics": ctx_metrics,
            "top5_skus": top5_skus,
            "top5_cats": top5_cats,
            "top5_margins": top5_margins,
            "top5_unit_profits": top5_profits,
            "top5_novelties": top5_novs,
            "top5_stabilities": top5_stabs,
            "top5_relevances": top5_relevs,
            "top5_temporals": top5_temps,
            "top5_bvs": top5_bvs,
            "reranked_vs_trad_top5": reranked_vs_trad,
            "mean_ctx_margin": float(np.mean(top5_margins)) if top5_margins else None,
            "mean_ctx_novelty": float(np.mean(top5_novs)) if top5_novs else None,
        })

    agg = aggregate_corpus_metrics(
        rows,
        k_values=EVAL_TOP_KS,
        total_catalogue_skus=total_catalogue_skus,
        total_catalogue_categories=total_catalogue_categories,
    )
    agg["variant"] = variant_name
    agg["mode"] = mode
    return agg, topk_map, rows


def _compute_pareto_frontier(variants: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Identify non-dominated variants across (HR@5, Est. Margin %, Mean Novelty, SKU Coverage)."""
    out = []
    for cand in variants:
        c_hr5 = cand["overall_metrics"]["hit_rate_at_5"]
        c_mar = cand["catalog_and_business_metrics_top5"].get("mean_estimated_gross_margin_pct") or 0.0
        c_nov = cand["catalog_and_business_metrics_top5"].get("mean_novelty_score") or 0.0
        c_cov = cand["catalog_and_business_metrics_top5"].get("sku_catalog_coverage") or 0.0
        dominated_by = []
        for other in variants:
            if other["variant"] == cand["variant"]:
                continue
            o_hr5 = other["overall_metrics"]["hit_rate_at_5"]
            o_mar = other["catalog_and_business_metrics_top5"].get("mean_estimated_gross_margin_pct") or 0.0
            o_nov = other["catalog_and_business_metrics_top5"].get("mean_novelty_score") or 0.0
            o_cov = other["catalog_and_business_metrics_top5"].get("sku_catalog_coverage") or 0.0
            ge_all = o_hr5 >= c_hr5 and o_mar >= c_mar and o_nov >= c_nov and o_cov >= c_cov
            gt_one = o_hr5 > c_hr5 or o_mar > c_mar or o_nov > c_nov or o_cov > c_cov
            if ge_all and gt_one:
                dominated_by.append(other["variant"])
        out.append({
            "variant": cand["variant"],
            "mode": cand["mode"],
            "hit_rate_at_5": c_hr5,
            "ndcg_at_5": cand["overall_metrics"]["ndcg_at_5"],
            "mean_estimated_gross_margin_pct": cand["catalog_and_business_metrics_top5"].get("mean_estimated_gross_margin_pct"),
            "mean_novelty_score": cand["catalog_and_business_metrics_top5"].get("mean_novelty_score"),
            "mean_stability_score": cand["catalog_and_business_metrics_top5"].get("mean_stability_score"),
            "sku_catalog_coverage": c_cov,
            "is_pareto_efficient": len(dominated_by) == 0,
            "dominated_by": dominated_by,
        })
    return out


def run_final_held_out_evaluation() -> Dict[str, Any]:
    """Execute single-shot frozen Phase 9 held-out evaluation across synthetic & legacy test sets."""
    t_start = time.perf_counter()
    proto_path = PHASE9_ARTIFACTS_DIR / "frozen_experimental_protocol.json"
    if not proto_path.exists():
        raise FileNotFoundError("Must run freeze_experimental_protocol() before final held-out test access!")
    protocol = json.loads(proto_path.read_text(encoding="utf-8"))

    # --- 1. BasketIQ Synthetic (Dataset C: 1,905 held-out orders) ---
    syn_state = _build_training_state("basketiq_synthetic")
    syn_orders, syn_items, syn_boundary = _load_held_out_test_slice("basketiq_synthetic")

    cases_001, syn_denom = _prescore_test_baskets("basketiq_synthetic", syn_orders, syn_items, syn_state, 0.01)
    cases_0005, _ = _prescore_test_baskets("basketiq_synthetic", syn_orders, syn_items, syn_state, 0.005)

    pop_res, _, pop_rows = _score_variant_with_contexts(
        cases_0005, "popularity_baseline", "popularity", None,
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10,
    )

    trad_001, trad_001_topk, trad_001_rows = _score_variant_with_contexts(
        cases_001, "traditional_0.01", "traditional_mba", None,
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10,
    )
    bal_001, _, bal_001_rows = _score_variant_with_contexts(
        cases_001, "enhanced_balanced_0.01", "enhanced_mba", WEIGHT_PROFILES["balanced"],
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_001_topk,
    )
    a_s_001_wp = _make_ablation_profile("A_plus_S_0.01", {"association_strength": 0.30, "stability": 0.10})
    a_s_001, _, _ = _score_variant_with_contexts(
        cases_001, "association_plus_stability_0.01", "enhanced_mba", a_s_001_wp,
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_001_topk,
    )

    trad_0005, trad_0005_topk, trad_0005_rows = _score_variant_with_contexts(
        cases_0005, "traditional_0.005", "traditional_mba", None,
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10,
    )
    bal_0005, bal_0005_topk, bal_0005_rows = _score_variant_with_contexts(
        cases_0005, "enhanced_balanced_0.005", "enhanced_mba", WEIGHT_PROFILES["balanced"],
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_0005_topk,
    )
    rel_0005, rel_topk, _ = _score_variant_with_contexts(
        cases_0005, "enhanced_relevance_0.005", "enhanced_mba", WEIGHT_PROFILES["relevance_oriented"],
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_0005_topk,
    )
    bus_0005, bus_topk, _ = _score_variant_with_contexts(
        cases_0005, "enhanced_business_0.005", "enhanced_mba", WEIGHT_PROFILES["business_oriented"],
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_0005_topk,
    )
    disc_0005, disc_topk, _ = _score_variant_with_contexts(
        cases_0005, "enhanced_discovery_0.005", "enhanced_mba", WEIGHT_PROFILES["discovery_oriented"],
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_0005_topk,
    )
    a_s_0005_wp = _make_ablation_profile("A_plus_S_0.005", {"association_strength": 0.30, "stability": 0.10})
    a_s_0005, _, a_s_0005_rows = _score_variant_with_contexts(
        cases_0005, "association_plus_stability_0.005", "enhanced_mba", a_s_0005_wp,
        train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_0005_topk,
    )

    synthetic_baselines = [
        pop_res,
        trad_001,
        bal_001,
        a_s_001,
        trad_0005,
        bal_0005,
        rel_0005,
        bus_0005,
        disc_0005,
        a_s_0005,
    ]

    # Weight Sensitivity on both 0.005 & 0.01 with Jaccard agreement vs Balanced
    weight_sensitivity: Dict[str, Any] = {}
    for supp_key, supp_cases, t_topk, ref_bal in (
        ("min_support_0.005", cases_0005, trad_0005_topk, bal_0005_topk),
        ("min_support_0.01", cases_001, trad_001_topk, None),
    ):
        prof_map: Dict[str, Any] = {}
        bal_base_topk = ref_bal
        for wp_name, wp_obj in WEIGHT_PROFILES.items():
            res, wp_topk, _ = _score_variant_with_contexts(
                supp_cases, wp_name, "enhanced_mba", wp_obj,
                train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=t_topk,
            )
            if bal_base_topk is None and wp_name == "balanced":
                bal_base_topk = wp_topk
            overlaps = []
            exact = 0
            cov = 0
            for tx_id, la in (bal_base_topk or {}).items():
                lb = wp_topk.get(tx_id, [])
                if not la:
                    continue
                cov += 1
                if la == lb:
                    exact += 1
                u = len(set(la) | set(lb))
                if u > 0:
                    overlaps.append(len(set(la) & set(lb)) / float(u))
            res["top5_jaccard_vs_balanced"] = round(float(np.mean(overlaps)), 6) if overlaps else 1.0
            res["top5_exact_order_agreement_vs_balanced"] = round(exact / float(cov), 6) if cov else 1.0
            res["weights"] = wp_obj.as_dict()
            prof_map[wp_name] = res
        weight_sensitivity[supp_key] = prof_map

    # Ablation Study on held-out min_support=0.005
    ablation_specs = [
        ("A_only", {"association_strength": 1.0}),
        ("A_plus_R", {"association_strength": 0.30, "customer_relevance": 0.25}),
        ("A_plus_P", {"association_strength": 0.30, "profitability": 0.15}),
        ("A_plus_S", {"association_strength": 0.30, "stability": 0.10}),
        ("A_plus_N", {"association_strength": 0.30, "novelty": 0.10}),
        ("A_plus_T", {"association_strength": 0.30, "temporal_relevance": 0.10}),
        ("LeaveOut_R", {"association_strength": 0.30, "profitability": 0.15, "stability": 0.10, "novelty": 0.10, "temporal_relevance": 0.10}),
        ("LeaveOut_P", {"association_strength": 0.30, "customer_relevance": 0.25, "stability": 0.10, "novelty": 0.10, "temporal_relevance": 0.10}),
        ("LeaveOut_S", {"association_strength": 0.30, "customer_relevance": 0.25, "profitability": 0.15, "novelty": 0.10, "temporal_relevance": 0.10}),
        ("LeaveOut_N", {"association_strength": 0.30, "customer_relevance": 0.25, "profitability": 0.15, "stability": 0.10, "temporal_relevance": 0.10}),
        ("LeaveOut_T", {"association_strength": 0.30, "customer_relevance": 0.25, "profitability": 0.15, "stability": 0.10, "novelty": 0.10}),
    ]
    ablation_out: List[Dict[str, Any]] = [trad_0005]
    for v_name, w_map in ablation_specs:
        wp = _make_ablation_profile(v_name, w_map)
        v_res, _, _ = _score_variant_with_contexts(
            cases_0005, v_name, "enhanced_mba", wp,
            train_state=syn_state, total_catalogue_skus=180, total_catalogue_categories=10, traditional_topk_by_tx=trad_0005_topk,
        )
        v_res["normalized_weights"] = wp.as_dict()
        ablation_out.append(v_res)
    bal_copy = dict(bal_0005)
    bal_copy["variant"] = "Full_BVS_Balanced"
    bal_copy["normalized_weights"] = WEIGHT_PROFILES["balanced"].as_dict()
    ablation_out.append(bal_copy)

    # Statistical Uncertainty (Customer-cluster bootstrap CIs + Paired comparisons)
    cids = [r["customer_id"] for r in trad_0005_rows]
    ci_summary = {}
    for label, rlist in (
        ("popularity_baseline", pop_rows),
        ("traditional_0.01", trad_001_rows),
        ("enhanced_balanced_0.01", bal_001_rows),
        ("traditional_0.005", trad_0005_rows),
        ("enhanced_balanced_0.005", bal_0005_rows),
        ("association_plus_stability_0.005", a_s_0005_rows),
    ):
        ci_summary[label] = {
            "hit_rate_at_5": compute_customer_cluster_bootstrap_ci(cids, [x["metrics"]["hit_rate_at_5"] for x in rlist]),
            "ndcg_at_5": compute_customer_cluster_bootstrap_ci(cids, [x["metrics"]["ndcg_at_5"] for x in rlist]),
            "mrr": compute_customer_cluster_bootstrap_ci(cids, [x["metrics"]["mrr"] for x in rlist]),
        }

    paired_tests = [
        paired_customer_cluster_comparison(
            cids,
            [x["metrics"]["hit_rate_at_5"] for x in trad_0005_rows],
            [x["metrics"]["hit_rate_at_5"] for x in bal_0005_rows],
            label_a="traditional_0.005", label_b="enhanced_balanced_0.005", metric_name="HitRate@5 (min_supp=0.005)",
        ),
        paired_customer_cluster_comparison(
            cids,
            [x["metrics"]["ndcg_at_5"] for x in trad_0005_rows],
            [x["metrics"]["ndcg_at_5"] for x in bal_0005_rows],
            label_a="traditional_0.005", label_b="enhanced_balanced_0.005", metric_name="NDCG@5 (min_supp=0.005)",
        ),
        paired_customer_cluster_comparison(
            cids,
            [x["metrics"]["hit_rate_at_5"] for x in trad_0005_rows],
            [x["metrics"]["hit_rate_at_5"] for x in a_s_0005_rows],
            label_a="traditional_0.005", label_b="association_plus_stability_0.005", metric_name="HitRate@5 (min_supp=0.005)",
        ),
        paired_customer_cluster_comparison(
            cids,
            [x["metrics"]["hit_rate_at_5"] for x in trad_001_rows],
            [x["metrics"]["hit_rate_at_5"] for x in bal_001_rows],
            label_a="traditional_0.01", label_b="enhanced_balanced_0.01", metric_name="HitRate@5 (min_supp=0.01)",
        ),
        paired_customer_cluster_comparison(
            cids,
            [x["metrics"]["hit_rate_at_5"] for x in trad_001_rows],
            [x["metrics"]["hit_rate_at_5"] for x in trad_0005_rows],
            label_a="traditional_0.01", label_b="traditional_0.005", metric_name="HitRate@5 (Threshold 0.005 vs 0.01)",
        ),
    ]

    # Paired business margin & novelty on covered identical pools (0.005)
    cov_idx = [i for i, (ta, tb) in enumerate(zip(trad_0005_rows, bal_0005_rows)) if ta["covered"] and ta["mean_ctx_margin"] is not None]
    if cov_idx:
        cov_cids = [trad_0005_rows[i]["customer_id"] for i in cov_idx]
        paired_tests.append(
            paired_customer_cluster_comparison(
                cov_cids,
                [trad_0005_rows[i]["mean_ctx_margin"] for i in cov_idx],
                [bal_0005_rows[i]["mean_ctx_margin"] for i in cov_idx],
                label_a="traditional_0.005", label_b="enhanced_balanced_0.005", metric_name="Top-5 Est. Gross Margin % (Covered Baskets)",
            )
        )
        paired_tests.append(
            paired_customer_cluster_comparison(
                cov_cids,
                [trad_0005_rows[i]["mean_ctx_novelty"] for i in cov_idx],
                [bal_0005_rows[i]["mean_ctx_novelty"] for i in cov_idx],
                label_a="traditional_0.005", label_b="enhanced_balanced_0.005", metric_name="Top-5 Mean Novelty Score (Covered Baskets)",
            )
        )

    pareto = _compute_pareto_frontier(synthetic_baselines)

    # --- 2. Legacy Instacart (Dataset A: 75 held-out orders, exploratory) ---
    leg_state = _build_training_state("legacy_instacart")
    leg_orders, leg_items, leg_boundary = _load_held_out_test_slice("legacy_instacart")
    leg_cases, leg_denom = _prescore_test_baskets("legacy_instacart", leg_orders, leg_items, leg_state, 0.05)

    leg_pop, _, _ = _score_variant_with_contexts(
        leg_cases, "popularity_baseline", "popularity", None,
        train_state=leg_state, total_catalogue_skus=30, total_catalogue_categories=8,
    )
    leg_trad, leg_trad_topk, _ = _score_variant_with_contexts(
        leg_cases, "traditional_0.05", "traditional_mba", None,
        train_state=leg_state, total_catalogue_skus=30, total_catalogue_categories=8,
    )
    leg_bal, _, _ = _score_variant_with_contexts(
        leg_cases, "enhanced_balanced_0.05", "enhanced_mba", WEIGHT_PROFILES["balanced"],
        train_state=leg_state, total_catalogue_skus=30, total_catalogue_categories=8, traditional_topk_by_tx=leg_trad_topk,
    )
    leg_rel, _, _ = _score_variant_with_contexts(
        leg_cases, "enhanced_relevance_0.05", "enhanced_mba", WEIGHT_PROFILES["relevance_oriented"],
        train_state=leg_state, total_catalogue_skus=30, total_catalogue_categories=8, traditional_topk_by_tx=leg_trad_topk,
    )
    leg_disc, _, _ = _score_variant_with_contexts(
        leg_cases, "enhanced_discovery_0.05", "enhanced_mba", WEIGHT_PROFILES["discovery_oriented"],
        train_state=leg_state, total_catalogue_skus=30, total_catalogue_categories=8, traditional_topk_by_tx=leg_trad_topk,
    )

    elapsed = round(time.perf_counter() - t_start, 2)
    gen_ts = datetime.now(timezone.utc).isoformat()

    final_results = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "frozen_configuration_hash": protocol["frozen_configuration_hash"],
        "evaluated_at_utc": gen_ts,
        "evaluation_duration_sec": elapsed,
        "evaluation_scope": "FINAL_HELD_OUT_TEST_SET_SINGLE_SHOT",
        "datasets": {
            "basketiq_synthetic": {
                "is_synthetic": True,
                "train_rules_count_0.01": len(syn_state["models_by_support"][0.01]["rules"]),
                "train_rules_count_0.005": len(syn_state["models_by_support"][0.005]["rules"]),
                "boundary_check": syn_boundary,
                "denominators": syn_denom,
                "baselines": synthetic_baselines,
            },
            "legacy_instacart": {
                "is_synthetic": True,
                "exploratory_note": "Small-sample held-out benchmark (n=75), no calendar timestamps or monetary prices/costs; profitability & stability honestly UNAVAILABLE.",
                "train_rules_count_0.05": len(leg_state["models_by_support"][0.05]["rules"]),
                "boundary_check": leg_boundary,
                "denominators": leg_denom,
                "baselines": [leg_pop, leg_trad, leg_bal, leg_rel, leg_disc],
            },
        },
    }

    ablation_doc = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "frozen_configuration_hash": protocol["frozen_configuration_hash"],
        "dataset_id": "basketiq_synthetic",
        "min_support": 0.005,
        "denominators": syn_denom,
        "variants": ablation_out,
    }
    sens_doc = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "frozen_configuration_hash": protocol["frozen_configuration_hash"],
        "dataset_id": "basketiq_synthetic",
        "weight_profiles": {k: v.as_dict() for k, v in WEIGHT_PROFILES.items()},
        "by_min_support": weight_sensitivity,
    }
    stats_doc = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "frozen_configuration_hash": protocol["frozen_configuration_hash"],
        "seed": BOOTSTRAP_SEED,
        "bootstrap_replicates": BOOTSTRAP_REPLICATES,
        "cluster_unit": "canonical_customer_id",
        "confidence_intervals_95": ci_summary,
        "paired_comparisons": paired_tests,
    }
    pareto_doc = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "frozen_configuration_hash": protocol["frozen_configuration_hash"],
        "dataset_id": "basketiq_synthetic",
        "frontier": pareto,
    }

    _atomic_write_json(PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json", final_results)
    _atomic_write_json(PHASE9_ARTIFACTS_DIR / "ablation_study_results.json", ablation_doc)
    _atomic_write_json(PHASE9_ARTIFACTS_DIR / "weight_sensitivity_results.json", sens_doc)
    _atomic_write_json(PHASE9_ARTIFACTS_DIR / "statistical_uncertainty_results.json", stats_doc)
    _atomic_write_json(PHASE9_ARTIFACTS_DIR / "multi_objective_pareto.json", pareto_doc)
    _atomic_write_json(PHASE9_ARTIFACTS_DIR / "final_data_leakage_audit.json", protocol["pretest_leakage_audit"])
    _atomic_write_json(
        PHASE9_ARTIFACTS_DIR / "model_metadata.json",
        {
            "schema_version": PROTOCOL_VERSION,
            "experiment_id": EXPERIMENT_ID,
            "frozen_configuration_hash": protocol["frozen_configuration_hash"],
            "evaluated_at_utc": gen_ts,
            "duration_sec": elapsed,
            "artifact_hashes": {
                "frozen_protocol": sha256_file(proto_path),
                "final_evaluation_results": sha256_file(PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json"),
                "ablation_study_results": sha256_file(PHASE9_ARTIFACTS_DIR / "ablation_study_results.json"),
                "statistical_uncertainty_results": sha256_file(PHASE9_ARTIFACTS_DIR / "statistical_uncertainty_results.json"),
            },
            "known_limitations": [
                "Synthetic supermarket orders and demo unit costs; does not prove real-world consumer conversion or commercial profit uplift.",
                "External public Dataset B unavailable locally.",
                "Legacy dataset lacks timestamps and monetary prices/costs (n=75 exploratory).",
            ],
        },
    )
    return final_results
