"""
Deterministic Evidence-Based Explanations (Customer-Safe vs Administrative Breakdown).
Never fabricates customer history, never exposes confidential cost/margin values to public shoppers,
and never uses LLMs to invent explanations for numerical BVS scores.
"""

from typing import Any, Dict, List


def build_customer_explanation(
    candidate: Dict[str, Any],
    bvs_result: Dict[str, Any],
    components: Dict[str, Dict[str, Any]],
    dataset_id: str,
    is_synthetic: bool,
    mode: str,
) -> Dict[str, Any]:
    """
    Generate verified public customer explanation tags and sentence strictly backed by evidence.
    Cost prices, gross margins, and raw profitability values are intentionally OMITTED here.
    """
    primary_rule = candidate["primary_rule"]
    ant_names = " + ".join(primary_rule.get("antecedent_names") or primary_rule.get("antecedent", []))
    conf_pct = round(float(primary_rule["confidence"]) * 100.0, 1)
    lift_val = float(primary_rule["lift"])
    origin = f"simulated BasketIQ dataset ({dataset_id})" if is_synthetic else f"historical dataset ({dataset_id})"

    reasons: List[str] = []
    tags: List[str] = []

    if mode == "cold_start_contextual":
        reasons.append(f"Recommended based on your current basket ({ant_names}: {conf_pct:.1f}% co-purchase confidence, {lift_val:.2f}x lift in the {origin}).")
        tags.append("Recommended based on your current basket")
    else:
        reasons.append(f"Frequently purchased with {ant_names} in the {origin} ({conf_pct:.1f}% confidence, {lift_val:.2f}x lift).")
        tags.append("Frequently purchased together")

    rel = components.get("customer_relevance", {})
    if rel.get("available"):
        if rel.get("matched_previous_product"):
            tags.append("Matches your previous purchases")
        elif rel.get("matched_preferred_category"):
            tags.append("Matches a category you have purchased previously")
        elif (rel.get("subscores") or {}).get("segment_preference", 0.0) >= 0.40:
            tags.append("Popular among similar shopping profiles")

    temp = components.get("temporal_relevance", {})
    if temp.get("available") and (temp.get("product_affinity_ratio") or 1.0) >= 1.25:
        ctx = str(temp.get("context_key", "")).replace("period:", "").replace("_", " ").lower()
        tags.append(f"Relevant to {ctx} shopping")

    stab = components.get("stability", {})
    if stab.get("available") and float(stab.get("score") or 0.0) >= 0.65:
        tags.append("Consistent historical association")

    nov = components.get("novelty", {})
    if nov.get("available") and nov.get("mode") == "GLOBAL_PLUS_CUSTOMER_UNFAMILIARITY" and float(nov.get("customer_unfamiliarity") or 0.0) >= 0.90:
        tags.append("Discover something related to your basket")

    # Deduplicate tags cleanly while preserving order
    unique_tags = list(dict.fromkeys(tags))
    detail_note = " · ".join(unique_tags[:3])
    headline = reasons[0] if not unique_tags[1:] else f"{reasons[0]} ({'; '.join(unique_tags[1:3])}.)"

    return {
        "headline": headline,
        "reason_tags": unique_tags,
    }


def build_admin_breakdown(
    candidate: Dict[str, Any],
    bvs_result: Dict[str, Any],
    components: Dict[str, Dict[str, Any]],
    trad_rank: int,
    enh_rank: int,
    dataset_id: str,
    model_version: str,
    public_explanation: Dict[str, Any],
) -> Dict[str, Any]:
    """Full administrative inspection payload reconciling all 6 components & synthetic cost provenance."""
    rule = candidate["primary_rule"]
    prof = components.get("profitability", {})
    return {
        "canonicalProductId": candidate["canonical_product_id"],
        "sku": candidate["sku"],
        "productName": candidate["product_name"],
        "datasetId": dataset_id,
        "modelVersion": model_version,
        "traditionalRank": trad_rank,
        "enhancedRank": enh_rank,
        "rankShift": trad_rank - enh_rank,
        "supportingRuleIds": candidate["supporting_rule_ids"],
        "supportingRuleCount": candidate["supporting_rule_count"],
        "primaryRuleId": rule["rule_id"],
        "antecedentNames": rule.get("antecedent_names", rule["antecedent"]),
        "rawMetrics": {
            "support": rule["support"],
            "confidence": rule["confidence"],
            "lift": rule["lift"],
            "leverage": rule.get("leverage"),
            "conviction": rule.get("conviction"),
            "convictionIsInfinite": bool(rule.get("conviction_is_infinite", False)),
            "antecedentSupportCount": rule.get("antecedent_support_count"),
            "consequentSupportCount": rule.get("consequent_support_count"),
            "combinedSupportCount": rule.get("combined_support_count"),
        },
        "componentScores": bvs_result["component_scores"],
        "configuredWeights": bvs_result["configured_weights"],
        "effectiveWeights": bvs_result["effective_weights"],
        "componentContributions": bvs_result["contributions"],
        "availableComponents": bvs_result["available_components"],
        "unavailableComponents": bvs_result["unavailable_components"],
        "evidenceCoverage": bvs_result["evidence_coverage"],
        "renormalized": bvs_result["renormalized"],
        "bvs": bvs_result["bvs"],
        "bvs100": bvs_result["bvs_100"],
        "weightProfile": bvs_result["weight_profile"],
        "weightConfigHash": bvs_result["weight_config_hash"],
        "profitabilityDetails": {
            "available": bool(prof.get("available")),
            "costPriceSource": prof.get("cost_price_source", "UNAVAILABLE"),
            "sellingPrice": prof.get("selling_price"),
            "costPrice": prof.get("cost_price"),
            "estimatedUnitGrossProfit": prof.get("estimated_unit_gross_profit"),
            "estimatedGrossMarginPct": prof.get("estimated_gross_margin_pct"),
        },
        "componentDetails": components,
        "explanationReasons": public_explanation["reason_tags"],
        "explanationHeadline": public_explanation["headline"],
    }
