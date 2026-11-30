"""
Recommendation Ranking Engine Supporting Traditional, Enhanced BVS, Cold-Start Contextual,
and Popularity Fallback Modes with Strict Tie-Breaking and Public vs Admin Privacy Isolation.
"""

from typing import Any, Dict, List, Optional, Set

from .association_strength import compute_association_strength
from .candidates import generate_eligible_candidates
from .config import BVSWeightProfile, EnhancedMBAConfig, PHASE6_SCHEMA_VERSION, get_weight_profile
from .customer_relevance import compute_customer_relevance
from .explanations import build_admin_breakdown, build_customer_explanation
from .novelty import compute_novelty_score
from .profitability import compute_profitability_score
from .scoring import compute_composite_bvs
from .temporal_relevance import compute_temporal_relevance_score


def rank_recommendations(
    basket_canonical_ids: List[str],
    rules: List[Dict[str, Any]],
    catalogue_by_cid: Dict[str, Dict[str, Any]],
    norm_params: Dict[str, Any],
    stability_by_rule: Dict[str, Dict[str, Any]],
    novelty_catalog: Dict[str, Any],
    temporal_prod_entries: Dict[str, Dict[str, Any]],
    temporal_rule_entries: Dict[str, Dict[str, Any]],
    global_popularity: List[Dict[str, Any]],
    dataset_id: str = "basketiq_synthetic",
    is_synthetic: bool = True,
    mode: str = "enhanced_mba",
    weight_profile_name: str = "balanced",
    custom_weights: Optional[BVSWeightProfile] = None,
    canonical_customer_id: Optional[str] = None,
    customer_profile: Optional[Dict[str, Any]] = None,
    rfm_record: Optional[Dict[str, Any]] = None,
    customer_prod_affinities: Optional[List[Dict[str, Any]]] = None,
    customer_cat_affinities: Optional[List[Dict[str, Any]]] = None,
    segment_penetration: Optional[Dict[str, float]] = None,
    context_key: Optional[str] = None,
    active_skus: Optional[Set[str]] = None,
    limit: int = 4,
    include_admin_breakdown: bool = False,
    config: Optional[EnhancedMBAConfig] = None,
) -> Dict[str, Any]:
    """
    Execute the complete 20-step Phase 6 recommendation pipeline:
      1. Resolve basket, customer & context.
      2. Retrieve eligible singleton-consequent association candidates.
      3. Score A, R, P, S, N, T independently with missing-component renormalization.
      4. Rank deterministically according to `mode` ('enhanced_mba', 'traditional_mba', 'cold_start_contextual', 'popularity_fallback').
      5. Strip confidential cost/profitability breakdown unless `include_admin_breakdown=True`.
    """
    cfg = config or EnhancedMBAConfig(dataset_id=dataset_id, weight_profile=weight_profile_name)
    wp = custom_weights or get_weight_profile(weight_profile_name)
    requested_mode = (mode or "enhanced_mba").strip().lower()
    if requested_mode not in {"enhanced_mba", "traditional_mba", "cold_start_contextual", "popularity_fallback"}:
        raise ValueError(f"Unsupported recommendation mode: {mode}")

    catalogue_skus = {str(v.get("sku")) for v in catalogue_by_cid.values() if v.get("sku")} if dataset_id == "basketiq_synthetic" else None

    if requested_mode == "popularity_fallback":
        return _popularity_fallback_response(
            basket_canonical_ids, global_popularity, catalogue_by_cid, active_skus, dataset_id, is_synthetic, limit
        )

    cand_res = generate_eligible_candidates(
        basket_canonical_ids=basket_canonical_ids,
        rules=rules,
        dataset_id=dataset_id,
        active_skus=active_skus,
        catalogue_skus=catalogue_skus,
    )
    candidates = cand_res["candidates"]
    if not candidates:
        return {
            "datasetId": dataset_id,
            "modeRequested": requested_mode,
            "modeUsed": "no_qualifying_rules",
            "isSynthetic": is_synthetic,
            "matchedRuleCount": 0,
            "candidateCount": 0,
            "recommendations": [],
        }

    # Pre-index customer history cleanly
    is_cold_start = (
        requested_mode == "cold_start_contextual"
        or not canonical_customer_id
        or not customer_profile
        or int(customer_profile.get("total_orders", 0)) <= 0
    )
    effective_tier = (
        "NO_HISTORY" if is_cold_start
        else ("ESTABLISHED_HISTORY" if int(customer_profile.get("total_orders", 0)) >= 5 else "LIMITED_HISTORY")
    )
    prod_aff_map = {a["canonical_product_id"]: a for a in (customer_prod_affinities or [])} if not is_cold_start else {}
    cat_aff_map = {a["category_slug"]: a for a in (customer_cat_affinities or [])} if not is_cold_start else {}
    seg_pen_map = segment_penetration or {}
    max_seg_pen = max(seg_pen_map.values()) if seg_pen_map else 0.0

    # First assign Traditional MBA rank across identical candidate pool
    trad_sorted = sorted(
        candidates,
        key=lambda c: (
            -float(c["primary_rule"]["confidence"]),
            -float(c["primary_rule"]["lift"]),
            -float(c["primary_rule"]["support"]),
            c["canonical_product_id"],
        ),
    )
    trad_rank_by_cid = {c["canonical_product_id"]: idx + 1 for idx, c in enumerate(trad_sorted)}

    scored_entries: List[Dict[str, Any]] = []
    for cand in candidates:
        cpid = cand["canonical_product_id"]
        rule = cand["primary_rule"]
        cat_item = catalogue_by_cid.get(cpid, {})
        c_slug = cat_item.get("categorySlug") or cat_item.get("category_slug")

        comp_a = compute_association_strength(rule, norm_params["association_strength"], cfg)
        comp_r = compute_customer_relevance(
            canonical_product_id=cpid,
            category_slug=c_slug,
            canonical_customer_id=None if is_cold_start else canonical_customer_id,
            customer_profile=None if is_cold_start else customer_profile,
            rfm_record=None if is_cold_start else rfm_record,
            prod_affinity_entry=prod_aff_map.get(cpid),
            cat_affinity_entry=cat_aff_map.get(c_slug) if c_slug else None,
            segment_penetration=float(seg_pen_map.get(cpid, 0.0)),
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
        comp_s = stability_by_rule.get(rule["rule_id"]) or {"available": False, "score": None, "reason": "STABILITY_UNAVAILABLE"}
        comp_n = compute_novelty_score(
            canonical_product_id=cpid,
            novelty_catalog=novelty_catalog,
            customer_history_tier=effective_tier,
            prod_affinity_entry=prod_aff_map.get(cpid),
            config=cfg,
        )
        comp_t = compute_temporal_relevance_score(
            canonical_product_id=cpid,
            rule_id=rule["rule_id"],
            context_key=context_key,
            temporal_product_entries=temporal_prod_entries,
            temporal_rule_entries=temporal_rule_entries,
        )

        components = {
            "association_strength": comp_a,
            "customer_relevance": comp_r,
            "profitability": comp_p,
            "stability": comp_s,
            "novelty": comp_n,
            "temporal_relevance": comp_t,
        }
        bvs_res = compute_composite_bvs(
            component_scores={k: v.get("score") for k, v in components.items()},
            weight_profile=wp,
            require_association_strength=cfg.require_association_strength,
        )
        scored_entries.append({
            "cand": cand,
            "components": components,
            "bvs": bvs_res,
            "trad_rank": trad_rank_by_cid[cpid],
        })

    if requested_mode == "traditional_mba":
        ranked = sorted(scored_entries, key=lambda e: e["trad_rank"])
    else:
        ranked = sorted(
            scored_entries,
            key=lambda e: (
                -(e["bvs"]["bvs"] if e["bvs"]["bvs"] is not None else -1.0),
                -float(e["cand"]["primary_rule"]["confidence"]),
                -int(e["cand"]["primary_rule"].get("combined_support_count", 0)),
                e["cand"]["canonical_product_id"],
            ),
        )

    final_items: List[Dict[str, Any]] = []
    for enh_idx, entry in enumerate(ranked[:limit], start=1):
        cand = entry["cand"]
        rule = cand["primary_rule"]
        bvs_res = entry["bvs"]
        components = entry["components"]
        mode_tag = "cold_start_contextual" if is_cold_start and requested_mode != "traditional_mba" else requested_mode

        pub_exp = build_customer_explanation(
            candidate=cand,
            bvs_result=bvs_res,
            components=components,
            dataset_id=dataset_id,
            is_synthetic=is_synthetic,
            mode=mode_tag,
        )

        item_payload: Dict[str, Any] = {
            "canonicalProductId": cand["canonical_product_id"],
            "sku": cand["sku"],
            "productName": cand["product_name"],
            "datasetId": dataset_id,
            "isSynthetic": is_synthetic,
            "mode": mode_tag,
            "isAssociationRule": True,
            "metricsAvailable": True,
            "ruleId": rule["rule_id"],
            "supportingRuleIds": cand["supporting_rule_ids"],
            "supportingRuleCount": cand["supporting_rule_count"],
            "antecedents": rule["antecedent"],
            "antecedentNames": rule.get("antecedent_names", rule["antecedent"]),
            "support": round(float(rule["support"]), 6),
            "confidence": round(float(rule["confidence"]), 6),
            "lift": round(float(rule["lift"]), 6),
            "combinedSupportCount": int(rule["combined_support_count"]),
            "totalTrainingTransactions": int(rule["total_transactions"]),
            "traditionalRank": entry["trad_rank"],
            "enhancedRank": enh_idx,
            "businessValueScore": round(float(bvs_res["bvs"]), 6) if bvs_res["bvs"] is not None else None,
            "businessValueScore100": bvs_res["bvs_100"],
            "score": round(float(bvs_res["bvs"]), 6) if (requested_mode != "traditional_mba" and bvs_res["bvs"] is not None) else round(float(rule["confidence"]), 6),
            "weightProfile": bvs_res.get("weight_profile"),
            "evidenceCoverage": bvs_res.get("evidence_coverage"),
            "reason": pub_exp["headline"],
            "explanationTags": pub_exp["reason_tags"],
            "personalizedHistoryUsed": bool(components["customer_relevance"].get("available")),
            "historyTier": effective_tier,
        }
        if include_admin_breakdown:
            item_payload["adminBreakdown"] = build_admin_breakdown(
                candidate=cand,
                bvs_result=bvs_res,
                components=components,
                trad_rank=entry["trad_rank"],
                enh_rank=enh_idx,
                dataset_id=dataset_id,
                model_version=PHASE6_SCHEMA_VERSION,
                public_explanation=pub_exp,
            )
        final_items.append(item_payload)

    return {
        "datasetId": dataset_id,
        "modeRequested": requested_mode,
        "modeUsed": "cold_start_contextual" if (is_cold_start and requested_mode == "enhanced_mba") else requested_mode,
        "weightProfile": wp.name,
        "isSynthetic": is_synthetic,
        "historyTier": effective_tier,
        "contextKey": context_key,
        "matchedRuleCount": cand_res["matched_rule_count"],
        "candidateCount": len(candidates),
        "recommendations": final_items,
    }


def _popularity_fallback_response(
    basket_canonical_ids: List[str],
    global_popularity: List[Dict[str, Any]],
    catalogue_by_cid: Dict[str, Dict[str, Any]],
    active_skus: Optional[Set[str]],
    dataset_id: str,
    is_synthetic: bool,
    limit: int,
) -> Dict[str, Any]:
    basket_set = set(basket_canonical_ids)
    recs: List[Dict[str, Any]] = []
    for pop in global_popularity:
        cpid = pop["canonical_product_id"]
        if cpid in basket_set:
            continue
        cat_item = catalogue_by_cid.get(cpid, {})
        sku = cat_item.get("sku") or (cpid.split(":", 1)[1] if cpid.startswith("basketiq:") else None)
        if dataset_id == "basketiq_synthetic" and active_skus is not None and (not sku or sku not in active_skus):
            continue
        recs.append({
            "canonicalProductId": cpid,
            "sku": sku,
            "productName": pop.get("product_name", cpid),
            "datasetId": dataset_id,
            "isSynthetic": is_synthetic,
            "mode": "popularity_fallback",
            "isAssociationRule": False,
            "metricsAvailable": False,
            "support": None,
            "confidence": None,
            "lift": None,
            "score": round(float(pop["basket_penetration"]), 6),
            "reason": f"Global training basket frequency baseline in {dataset_id} (no association rule used).",
            "explanationTags": ["Global popularity fallback"],
            "personalizedHistoryUsed": False,
        })
        if len(recs) >= limit:
            break
    return {
        "datasetId": dataset_id,
        "modeRequested": "popularity_fallback",
        "modeUsed": "popularity_fallback",
        "isSynthetic": is_synthetic,
        "matchedRuleCount": 0,
        "candidateCount": len(recs),
        "recommendations": recs,
    }
