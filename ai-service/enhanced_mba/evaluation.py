"""
Strictly Leakage-Free Chronological Sub-Training Validation, Preliminary Ablation Study,
and BVS Weight Sensitivity Analysis (Phase 6).

CRITICAL METHODOLOGICAL GUARD:
  - Evaluates ONLY inside the 7,620 synthetic training split by taking a chronological
    80/20 sub-split (first 6,096 orders = sub_train, last 1,524 orders = sub_val).
  - Never touches the 1,905 synthetic held-out test transactions or 75 legacy held-out
    test transactions (reserved strictly for final post-Phase 6 evaluation).
  - Re-mines FP-Growth rules (at both 0.01 and 0.005 support), Phase 5 customer profiles,
    RFM, affinities, temporal probabilities, normalization bounds, rule stability, and
    novelty catalogs strictly on sub_train (6,096 orders).
"""

import math
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from intelligence.affinity import compute_customer_and_segment_affinities
from intelligence.clustering import fit_kmeans_segmentation
from intelligence.config import IntelligenceConfig
from intelligence.customer_profiles import build_customer_profiles
from intelligence.loader import LoadedIntelligenceData
from intelligence.rfm import compute_rfm_and_segments
from intelligence.temporal import compute_temporal_intelligence
from mining.association_rules import generate_association_rules
from mining.config import MiningConfig
from mining.encoding import encode_transactions
from mining.fp_growth import mine_frequent_itemsets_fpgrowth

from .association_strength import compute_association_strength, fit_association_strength_params
from .artifacts import _atomic_write_json
from .candidates import generate_eligible_candidates
from .config import BVSWeightProfile, COMPONENT_KEYS, EnhancedMBAConfig, WEIGHT_PROFILES
from .customer_relevance import compute_customer_relevance
from .novelty import compute_novelty_score, fit_novelty_catalog
from .profitability import compute_profitability_score, fit_profitability_normalization_params
from .scoring import compute_composite_bvs
from .stability import compute_dataset_rule_stability
from .temporal_relevance import compute_temporal_relevance_score


def _build_subtrain_loaded_data(
    full_data: LoadedIntelligenceData,
    sub_orders: pd.DataFrame,
    sub_items: pd.DataFrame,
) -> LoadedIntelligenceData:
    sub_max_ts = sub_orders["_ts_utc"].max()
    sub_cust_count = int(sub_orders["canonical_customer_id"].nunique())
    return LoadedIntelligenceData(
        dataset_id=full_data.dataset_id,
        provenance=dict(full_data.provenance),
        is_synthetic=full_data.is_synthetic,
        has_calendar_dates=full_data.has_calendar_dates,
        has_monetary=full_data.has_monetary,
        rfm_capability=full_data.rfm_capability,
        split_strategy="CHRONOLOGICAL_SUBTRAIN_80_20",
        training_cutoff_timestamp=sub_max_ts.isoformat() if pd.notna(sub_max_ts) else None,
        input_dataset_hash=full_data.input_dataset_hash,
        training_split_hash=f"{full_data.training_split_hash}::subtrain_{len(sub_orders)}",
        total_training_transactions=int(len(sub_orders)),
        total_training_customers=sub_cust_count,
        test_transactions_excluded=full_data.test_transactions_excluded,
        items_df=sub_items.copy(),
        orders_df=sub_orders.copy(),
        product_lookup=full_data.product_lookup,
        category_lookup=full_data.category_lookup,
    )


def _mine_subtrain_rules(
    sub_data: LoadedIntelligenceData,
    min_support: float,
    min_confidence: float = 0.20,
    min_lift: float = 1.0,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    grouped = (
        sub_data.items_df.groupby("canonical_transaction_id")["canonical_product_id"]
        .apply(lambda s: tuple(sorted(set(s.astype(str)))))
        .tolist()
    )
    cfg = MiningConfig(
        dataset_id=sub_data.dataset_id,
        algorithm="fp_growth",
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
    )
    enc = encode_transactions(grouped)
    itemsets, supp_counts, diag = mine_frequent_itemsets_fpgrowth(grouped, cfg, encoded=enc)
    rules, rule_stats = generate_association_rules(
        support_counts=supp_counts,
        total_transactions=enc.total_transactions,
        config=cfg,
        product_metadata=sub_data.product_lookup,
        provenance=sub_data.provenance,
    )
    return rules, {"diagnostics": diag, "rule_stats": rule_stats, "itemset_count": len(itemsets)}


def _fit_subtrain_state(
    sub_data: LoadedIntelligenceData,
    catalogue_by_cid: Dict[str, Dict[str, Any]],
    catalogue_list: List[Dict[str, Any]],
    support_thresholds: Tuple[float, ...] = (0.01, 0.005),
) -> Dict[str, Any]:
    intel_cfg = IntelligenceConfig(dataset_id=sub_data.dataset_id)
    phase6_cfg = EnhancedMBAConfig(dataset_id=sub_data.dataset_id)

    profiles_payload = build_customer_profiles(sub_data, intel_cfg)
    rfm_payload = compute_rfm_and_segments(profiles_payload, intel_cfg)
    clustering_payload = fit_kmeans_segmentation(profiles_payload, sub_data.items_df, intel_cfg)
    affinities_payload = compute_customer_and_segment_affinities(
        sub_data, profiles_payload, rfm_payload, clustering_payload, intel_cfg
    )

    prof_by_cid = {p["canonical_customer_id"]: p for p in profiles_payload.get("profiles", [])}
    rfm_by_cid = {r["canonical_customer_id"]: r for r in rfm_payload.get("rfm_records", [])}
    cust_prod_aff = affinities_payload.get("customer_product_affinity", {})
    cust_cat_aff = affinities_payload.get("customer_category_affinity", {})
    seg_rfm_map = affinities_payload.get("segment_product_affinity", {}).get("rfm_segments", {})
    seg_prod_aff = {
        seg_name: (entry.get("product_penetration") or {})
        for seg_name, entry in seg_rfm_map.items()
    }

    novelty_catalog = fit_novelty_catalog(
        items_df=sub_data.items_df,
        total_transactions=sub_data.total_training_transactions,
        catalogue_product_ids=list(catalogue_by_cid.keys()),
        config=phase6_cfg,
    )
    prof_norm = fit_profitability_normalization_params(catalogue_list)

    models_by_support: Dict[float, Dict[str, Any]] = {}
    for min_supp in support_thresholds:
        rules, mine_meta = _mine_subtrain_rules(sub_data, min_support=min_supp)
        # Compute strictly isolated temporal intelligence using ONLY sub-train rules in a temp directory
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_root = Path(tmpdir)
            rules_path = tmp_root / sub_data.dataset_id / "fp_growth" / "association_rules.json"
            _atomic_write_json(rules_path, {"rules": rules})
            temporal_payload = compute_temporal_intelligence(sub_data, intel_cfg, phase4_artifact_root=tmp_root)

        temp_prod_entries = {
            f"{e['context_type']}:{e['context_value']}::{e['canonical_product_id']}": e
            for e in temporal_payload.get("temporal_product_affinity", {}).get("entries", [])
        }
        temp_rule_entries = {
            f"{e['context_key']}::{e['rule_id']}": e
            for e in temporal_payload.get("temporal_rule_contexts", {}).get("rules", [])
        }
        assoc_norm = fit_association_strength_params(rules)
        stability_map = compute_dataset_rule_stability(
            dataset_id=sub_data.dataset_id,
            orders_df=sub_data.orders_df,
            items_df=sub_data.items_df,
            rules=rules,
            has_calendar_dates=sub_data.has_calendar_dates,
            config=phase6_cfg,
        )["by_rule_id"]

        models_by_support[min_supp] = {
            "min_support": min_supp,
            "rules": rules,
            "mine_meta": mine_meta,
            "norm_params": {
                "association_strength": assoc_norm,
                "profitability": prof_norm,
            },
            "stability_by_rule": stability_map,
            "temporal_prod_entries": temp_prod_entries,
            "temporal_rule_entries": temp_rule_entries,
        }

    return {
        "prof_by_cid": prof_by_cid,
        "rfm_by_cid": rfm_by_cid,
        "cust_prod_aff": cust_prod_aff,
        "cust_cat_aff": cust_cat_aff,
        "seg_prod_aff": seg_prod_aff,
        "novelty_catalog": novelty_catalog,
        "models_by_support": models_by_support,
        "config": phase6_cfg,
    }


def _prescore_subval_baskets(
    sub_val_orders: pd.DataFrame,
    sub_val_items: pd.DataFrame,
    subtrain_state: Dict[str, Any],
    catalogue_by_cid: Dict[str, Dict[str, Any]],
    min_support: float,
) -> List[Dict[str, Any]]:
    """Precompute identical candidate sets and all 6 component scores once per validation basket."""
    model = subtrain_state["models_by_support"][min_support]
    cfg: EnhancedMBAConfig = subtrain_state["config"]
    rules = model["rules"]
    norm_params = model["norm_params"]
    stability_by_rule = model["stability_by_rule"]
    novelty_catalog = subtrain_state["novelty_catalog"]
    temp_prod = model["temporal_prod_entries"]
    temp_rule = model["temporal_rule_entries"]

    prof_by_cid = subtrain_state["prof_by_cid"]
    rfm_by_cid = subtrain_state["rfm_by_cid"]
    cust_prod_aff = subtrain_state["cust_prod_aff"]
    cust_cat_aff = subtrain_state["cust_cat_aff"]
    seg_prod_aff = subtrain_state["seg_prod_aff"]

    tx_items_map: Dict[str, List[str]] = (
        sub_val_items.groupby("canonical_transaction_id")["canonical_product_id"]
        .apply(lambda s: sorted(set(s.astype(str))))
        .to_dict()
    )

    ordered_val = sub_val_orders.sort_values(["_ts_utc", "canonical_transaction_id"])
    cases: List[Dict[str, Any]] = []
    eval_idx = 0
    for _, order_row in ordered_val.iterrows():
        tx_id = str(order_row["canonical_transaction_id"])
        items = tx_items_map.get(tx_id, [])
        if len(items) < 2:
            continue

        # Deterministic cyclic single-item holdout without alphabetical bias
        held_idx = eval_idx % len(items)
        eval_idx += 1
        target_item = items[held_idx]
        query_basket = [it for idx, it in enumerate(items) if idx != held_idx]

        cust_id = str(order_row["canonical_customer_id"])
        period = str(order_row.get("shopping_period") or "")
        context_key = f"period:{period}" if period else None

        cust_prof = prof_by_cid.get(cust_id)
        rfm_rec = rfm_by_cid.get(cust_id)
        is_cold = not cust_prof or int(cust_prof.get("total_orders", 0)) <= 0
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
            dataset_id="basketiq_synthetic",
        )
        scored_cands: List[Dict[str, Any]] = []
        for cand in cand_res["candidates"]:
            cpid = cand["canonical_product_id"]
            rule = cand["primary_rule"]
            cat_item = catalogue_by_cid.get(cpid, {})
            c_slug = cat_item.get("categorySlug") or cat_item.get("category_slug")

            comp_a = compute_association_strength(rule, norm_params["association_strength"], cfg)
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
                norm_params=norm_params["profitability"],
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
                "sku": cand["sku"],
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
            })

        cases.append({
            "tx_id": tx_id,
            "target_cpid": target_item,
            "is_cold_customer": is_cold,
            "candidates": scored_cands,
        })
    return cases


def _evaluate_scoring_variant(
    cases: List[Dict[str, Any]],
    variant_name: str,
    mode: str,
    weight_profile: Optional[BVSWeightProfile],
    total_catalogue_skus: int = 180,
    total_catalogue_categories: int = 10,
    traditional_topk_by_tx: Optional[Dict[str, List[str]]] = None,
) -> Tuple[Dict[str, Any], Dict[str, List[str]]]:
    n_total = len(cases)
    covered = 0
    k_list = (3, 5, 10)
    hits_all = {k: 0 for k in k_list}
    prec_all = {k: 0.0 for k in k_list}
    ndcg_all = {k: 0.0 for k in k_list}
    mrr_sum = 0.0

    unique_skus = set()
    unique_cats = set()
    margins: List[float] = []
    novs: List[float] = []
    stabs: List[float] = []
    relevs: List[float] = []
    temps: List[float] = []
    bvs_vals: List[float] = []
    rerank_diffs_top5 = 0
    topk_map: Dict[str, List[str]] = {}

    for case in cases:
        cands = case["candidates"]
        if not cands:
            continue
        covered += 1

        if mode == "traditional_mba":
            ranked = sorted(
                cands,
                key=lambda c: (
                    -float(c["rule"]["confidence"]),
                    -float(c["rule"]["lift"]),
                    -float(c["rule"]["support"]),
                    c["cpid"],
                ),
            )
            ranked_scores = [None] * len(ranked)
        else:
            scored_pairs = []
            for c in cands:
                bvs_res = compute_composite_bvs(c["scores"], weight_profile, require_association_strength=True)
                bvs_val = bvs_res["bvs"] if bvs_res["bvs"] is not None else -1.0
                scored_pairs.append((c, bvs_val))
            ranked_pairs = sorted(
                scored_pairs,
                key=lambda p: (
                    -p[1],
                    -float(p[0]["rule"]["confidence"]),
                    -int(p[0]["rule"].get("combined_support_count", 0)),
                    p[0]["cpid"],
                ),
            )
            ranked = [p[0] for p in ranked_pairs]
            ranked_scores = [p[1] for p in ranked_pairs]

        target = case["target_cpid"]
        ranked_cpids = [c["cpid"] for c in ranked]
        topk_map[case["tx_id"]] = ranked_cpids[:5]
        if traditional_topk_by_tx is not None and case["tx_id"] in traditional_topk_by_tx:
            if ranked_cpids[:5] != traditional_topk_by_tx[case["tx_id"]]:
                rerank_diffs_top5 += 1

        if target in ranked_cpids:
            rank_pos = ranked_cpids.index(target) + 1
            mrr_sum += 1.0 / float(rank_pos)
            for k in k_list:
                if rank_pos <= k:
                    hits_all[k] += 1
                    prec_all[k] += 1.0 / float(k)
                    ndcg_all[k] += 1.0 / math.log2(rank_pos + 1.0)

        for idx, c in enumerate(ranked[:5]):
            unique_skus.add(c["sku"] or c["cpid"])
            if c.get("category_slug"):
                unique_cats.add(c["category_slug"])
            if c.get("margin_pct") is not None:
                margins.append(float(c["margin_pct"]))
            if c["scores"].get("novelty") is not None:
                novs.append(float(c["scores"]["novelty"]))
            if c["scores"].get("stability") is not None:
                stabs.append(float(c["scores"]["stability"]))
            if c["scores"].get("customer_relevance") is not None:
                relevs.append(float(c["scores"]["customer_relevance"]))
            if c["scores"].get("temporal_relevance") is not None:
                temps.append(float(c["scores"]["temporal_relevance"]))
            if ranked_scores[idx] is not None and ranked_scores[idx] >= 0.0:
                bvs_vals.append(float(ranked_scores[idx]))

    overall_metrics: Dict[str, Any] = {}
    conditional_metrics: Dict[str, Any] = {}
    for k in k_list:
        overall_metrics[f"hit_rate_at_{k}"] = round(hits_all[k] / float(n_total), 6) if n_total else 0.0
        overall_metrics[f"precision_at_{k}"] = round(prec_all[k] / float(n_total), 6) if n_total else 0.0
        overall_metrics[f"recall_at_{k}"] = round(hits_all[k] / float(n_total), 6) if n_total else 0.0
        overall_metrics[f"ndcg_at_{k}"] = round(ndcg_all[k] / float(n_total), 6) if n_total else 0.0

        conditional_metrics[f"hit_rate_at_{k}"] = round(hits_all[k] / float(covered), 6) if covered else 0.0
        conditional_metrics[f"precision_at_{k}"] = round(prec_all[k] / float(covered), 6) if covered else 0.0
        conditional_metrics[f"recall_at_{k}"] = round(hits_all[k] / float(covered), 6) if covered else 0.0
        conditional_metrics[f"ndcg_at_{k}"] = round(ndcg_all[k] / float(covered), 6) if covered else 0.0

    overall_metrics["mrr"] = round(mrr_sum / float(n_total), 6) if n_total else 0.0
    conditional_metrics["mrr"] = round(mrr_sum / float(covered), 6) if covered else 0.0

    return {
        "variant": variant_name,
        "mode": mode,
        "evaluated_baskets": n_total,
        "covered_baskets": covered,
        "recommendation_availability_rate": round(covered / float(n_total), 6) if n_total else 0.0,
        "overall_metrics": overall_metrics,
        "conditional_on_recommendation_metrics": conditional_metrics,
        "catalog_and_business_metrics_top5": {
            "unique_recommended_skus": len(unique_skus),
            "sku_catalog_coverage": round(len(unique_skus) / float(total_catalogue_skus), 6),
            "unique_recommended_categories": len(unique_cats),
            "category_coverage": round(len(unique_cats) / float(total_catalogue_categories), 6),
            "mean_estimated_gross_margin_pct": round(float(np.mean(margins)), 4) if margins else None,
            "mean_novelty_score": round(float(np.mean(novs)), 6) if novs else None,
            "mean_stability_score": round(float(np.mean(stabs)), 6) if stabs else None,
            "mean_customer_relevance_score": round(float(np.mean(relevs)), 6) if relevs else None,
            "mean_temporal_relevance_score": round(float(np.mean(temps)), 6) if temps else None,
            "mean_bvs": round(float(np.mean(bvs_vals)), 6) if bvs_vals else None,
            "top5_rerank_rate_vs_traditional": (
                round(rerank_diffs_top5 / float(covered), 6) if (traditional_topk_by_tx is not None and covered) else 0.0
            ),
        },
    }, topk_map


def _make_ablation_profile(name: str, weights: Dict[str, float]) -> BVSWeightProfile:
    raw = {k: float(weights.get(k, 0.0)) for k in COMPONENT_KEYS}
    s = sum(raw.values())
    norm = {k: raw[k] / s for k in COMPONENT_KEYS}
    # Adjust largest weight by floating rounding residual so sum == 1.0 exactly
    max_k = max(COMPONENT_KEYS, key=lambda k: norm[k])
    other_sum = sum(v for k, v in norm.items() if k != max_k)
    norm[max_k] = 1.0 - other_sum
    return BVSWeightProfile(
        name=name,
        description=f"Preliminary ablation profile: {name}",
        **norm,
    )


def run_synthetic_subvalidation_suite(
    full_train_data: LoadedIntelligenceData,
    catalogue_by_cid: Dict[str, Dict[str, Any]],
    catalogue_list: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Execute complete zero-leakage sub-train (6,096) -> sub-val (1,524) validation suite:
      - Traditional vs Enhanced BVS at min_support=0.01 and 0.005
      - Preliminary component ablation study (incremental & leave-one-out)
      - Weight profile sensitivity comparison across 4 named profiles
    """
    ordered = full_train_data.orders_df.sort_values(["_ts_utc", "canonical_transaction_id"]).reset_index(drop=True)
    n_train = len(ordered)
    split_idx = int(round(0.80 * n_train))
    sub_train_orders = ordered.iloc[:split_idx].copy()
    sub_val_orders = ordered.iloc[split_idx:].copy()

    sub_train_max_ts = sub_train_orders["_ts_utc"].max()
    sub_val_min_ts = sub_val_orders["_ts_utc"].min()
    if not (sub_train_max_ts < sub_val_min_ts):
        raise RuntimeError(
            f"Chronological sub-split leakage check failed: sub_train_max={sub_train_max_ts} >= sub_val_min={sub_val_min_ts}"
        )

    sub_train_ids = set(sub_train_orders["canonical_transaction_id"].astype(str))
    sub_val_ids = set(sub_val_orders["canonical_transaction_id"].astype(str))
    sub_train_items = full_train_data.items_df[full_train_data.items_df["canonical_transaction_id"].astype(str).isin(sub_train_ids)].copy()
    sub_val_items = full_train_data.items_df[full_train_data.items_df["canonical_transaction_id"].astype(str).isin(sub_val_ids)].copy()

    sub_data = _build_subtrain_loaded_data(full_train_data, sub_train_orders, sub_train_items)
    subtrain_state = _fit_subtrain_state(sub_data, catalogue_by_cid, catalogue_list, support_thresholds=(0.01, 0.005))

    validation_by_support: Dict[str, Any] = {}
    sensitivity_by_support: Dict[str, Any] = {}
    cases_by_support: Dict[float, List[Dict[str, Any]]] = {}

    for supp in (0.01, 0.005):
        cases = _prescore_subval_baskets(sub_val_orders, sub_val_items, subtrain_state, catalogue_by_cid, supp)
        cases_by_support[supp] = cases
        supp_key = f"min_support_{supp}"

        trad_res, trad_topk = _evaluate_scoring_variant(cases, f"traditional_{supp}", "traditional_mba", None)
        enh_res, enh_topk = _evaluate_scoring_variant(
            cases, f"enhanced_balanced_{supp}", "enhanced_mba", WEIGHT_PROFILES["balanced"],
            traditional_topk_by_tx=trad_topk,
        )

        # Cold-start vs repeat-customer breakdown on sub_val
        cold_cases = [c for c in cases if c["is_cold_customer"]]
        repeat_cases = [c for c in cases if not c["is_cold_customer"]]
        cold_enh, _ = _evaluate_scoring_variant(cold_cases, "cold_start_subval", "enhanced_mba", WEIGHT_PROFILES["balanced"])
        repeat_enh, _ = _evaluate_scoring_variant(repeat_cases, "repeat_customer_subval", "enhanced_mba", WEIGHT_PROFILES["balanced"])

        validation_by_support[supp_key] = {
            "min_support": supp,
            "subtrain_rule_count": len(subtrain_state["models_by_support"][supp]["rules"]),
            "subtrain_itemset_count": subtrain_state["models_by_support"][supp]["mine_meta"]["itemset_count"],
            "traditional_mba": trad_res,
            "enhanced_mba_balanced": enh_res,
            "customer_tier_breakdown": {
                "cold_start_baskets": cold_enh,
                "repeat_customer_baskets": repeat_enh,
            },
        }

        # Weight Sensitivity on identical candidate pools
        sens_profiles: Dict[str, Any] = {}
        bal_topk = enh_topk
        for wp_name, wp_obj in WEIGHT_PROFILES.items():
            res, wp_topk = _evaluate_scoring_variant(
                cases, wp_name, "enhanced_mba", wp_obj, traditional_topk_by_tx=trad_topk
            )
            overlap_ratios: List[float] = []
            exact_order_vs_bal = 0
            covered_cnt = 0
            for tx_id, list_a in bal_topk.items():
                list_b = wp_topk.get(tx_id, [])
                if not list_a:
                    continue
                covered_cnt += 1
                if list_a == list_b:
                    exact_order_vs_bal += 1
                union_sz = len(set(list_a) | set(list_b))
                if union_sz > 0:
                    overlap_ratios.append(len(set(list_a) & set(list_b)) / float(union_sz))

            res["top5_jaccard_vs_balanced"] = round(float(np.mean(overlap_ratios)), 6) if overlap_ratios else 1.0
            res["top5_exact_order_agreement_vs_balanced"] = round(exact_order_vs_bal / float(covered_cnt), 6) if covered_cnt else 1.0
            sens_profiles[wp_name] = res
        sensitivity_by_support[supp_key] = sens_profiles

    # Preliminary Ablation Study on min_support=0.005 (richer multi-candidate pool) AND min_support=0.01 summary
    ablation_variants = [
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

    ablation_by_support: Dict[str, Any] = {}
    for supp in (0.005, 0.01):
        cases = cases_by_support[supp]
        trad_res, trad_topk = _evaluate_scoring_variant(cases, f"traditional_{supp}", "traditional_mba", None)
        variants_out: List[Dict[str, Any]] = [trad_res]
        for v_name, w_map in ablation_variants:
            wp = _make_ablation_profile(v_name, w_map)
            v_res, _ = _evaluate_scoring_variant(cases, v_name, "enhanced_mba", wp, traditional_topk_by_tx=trad_topk)
            v_res["normalized_weights"] = wp.as_dict()
            variants_out.append(v_res)
        full_res, _ = _evaluate_scoring_variant(
            cases, "Full_BVS_Balanced", "enhanced_mba", WEIGHT_PROFILES["balanced"], traditional_topk_by_tx=trad_topk
        )
        full_res["normalized_weights"] = WEIGHT_PROFILES["balanced"].as_dict()
        variants_out.append(full_res)
        ablation_by_support[f"min_support_{supp}"] = variants_out

    split_meta = {
        "split_strategy": "CHRONOLOGICAL_80_20_WITHIN_TRAINING_SET",
        "sub_train_transactions": int(len(sub_train_orders)),
        "sub_val_transactions": int(len(sub_val_orders)),
        "sub_train_max_timestamp_utc": sub_train_max_ts.isoformat(),
        "sub_val_min_timestamp_utc": sub_val_min_ts.isoformat(),
        "strict_chronological_disjointness": True,
        "held_out_test_transactions_untouched": full_train_data.test_transactions_excluded,
        "sub_val_evaluated_multi_item_baskets": len(cases_by_support[0.01]),
        "methodological_note": (
            "All FP-Growth rules, Phase 5 customer/temporal statistics, normalization parameters, "
            "rule stability, and novelty scores used in this table were fitted strictly inside sub_train "
            "(6,096 orders) with zero access to sub_val or held-out test transactions."
        ),
    }

    return {
        "validation_payload": {
            "validation_scope": "INTERNAL_TRAINING_SUBVALIDATION_ONLY",
            "split_metadata": split_meta,
            "by_min_support": validation_by_support,
        },
        "ablation_payload": {
            "validation_scope": "INTERNAL_TRAINING_SUBVALIDATION_ONLY",
            "split_metadata": split_meta,
            "by_min_support": ablation_by_support,
        },
        "sensitivity_payload": {
            "validation_scope": "INTERNAL_TRAINING_SUBVALIDATION_ONLY",
            "split_metadata": split_meta,
            "weight_profiles": {k: v.as_dict() for k, v in WEIGHT_PROFILES.items()},
            "by_min_support": sensitivity_by_support,
        },
    }
