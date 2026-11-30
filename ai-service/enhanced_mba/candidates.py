"""
Strict Candidate Generation from Genuine FP-Growth / ECLAT Association Rules (Phase 6).
Enforces full antecedent matching, singleton consequent clarity, active/in-stock eligibility,
namespace isolation, and deterministic multi-rule candidate deduplication.
"""

from typing import Any, Dict, List, Optional, Set, Tuple


def _extract_sku(cid: str) -> Optional[str]:
    if cid.startswith("basketiq:"):
        return cid.split(":", 1)[1]
    return None


def generate_eligible_candidates(
    basket_canonical_ids: List[str],
    rules: List[Dict[str, Any]],
    dataset_id: str,
    active_skus: Optional[Set[str]] = None,
    catalogue_skus: Optional[Set[str]] = None,
) -> Dict[str, Any]:
    """
    Generate unique eligible consequent candidates from satisfied rules:
      1. Complete antecedent X <= basket_set (no partial antecedent matches).
      2. Singleton consequent Y (len == 1) not already in basket_set (prevents misattributing multi-item consequent confidence).
      3. Valid namespace check + active/in-stock SKU check when provided.
      4. Multiple supporting rules recommending the same product P are merged deterministically
         by picking the strongest primary rule (confidence desc -> lift desc -> support desc -> rule_id asc)
         WITHOUT summing confidence probabilities, while preserving all supporting rule IDs.
    """
    basket_set = {str(x).strip() for x in basket_canonical_ids if x and str(x).strip()}
    if not basket_set or not rules:
        return {
            "matched_rule_count": 0,
            "candidates": [],
        }

    # Verify dataset namespace consistency against basket inputs
    if dataset_id == "basketiq_synthetic":
        basket_set = {cid for cid in basket_set if not cid.startswith("legacy_instacart:")}
    elif dataset_id == "legacy_instacart":
        basket_set = {cid for cid in basket_set if cid.startswith("legacy_instacart:")}

    grouped: Dict[str, List[Dict[str, Any]]] = {}
    matched_rule_count = 0

    for rule in rules:
        ant_set = set(rule.get("antecedent", []))
        cons_list = rule.get("consequent", [])
        if not ant_set or not ant_set.issubset(basket_set):
            continue
        # Only singleton consequents have exact product-level confidence without projection distortion
        if len(cons_list) != 1:
            continue
        cons_cid = str(cons_list[0]).strip()
        if not cons_cid or cons_cid in basket_set:
            continue

        sku = _extract_sku(cons_cid)
        if dataset_id == "basketiq_synthetic":
            if not sku:
                continue
            if catalogue_skus is not None and sku not in catalogue_skus:
                continue
            if active_skus is not None and sku not in active_skus:
                continue

        matched_rule_count += 1
        grouped.setdefault(cons_cid, []).append(rule)

    candidates: List[Dict[str, Any]] = []
    for cons_cid, supporting_rules in grouped.items():
        # Deterministic primary rule selection without summing confidences
        ordered_support = sorted(
            supporting_rules,
            key=lambda r: (
                -float(r["confidence"]),
                -float(r["lift"]),
                -float(r["support"]),
                r["rule_id"],
            ),
        )
        primary = ordered_support[0]
        sku = _extract_sku(cons_cid)
        cons_name = (primary.get("consequent_names") or [cons_cid])[0]

        candidates.append({
            "canonical_product_id": cons_cid,
            "sku": sku,
            "product_name": cons_name,
            "primary_rule": primary,
            "supporting_rule_ids": [r["rule_id"] for r in ordered_support],
            "supporting_rule_count": len(ordered_support),
            "aggregation_policy": "max_confidence_then_lift_then_support_primary_rule",
        })

    candidates.sort(
        key=lambda c: (
            -float(c["primary_rule"]["confidence"]),
            -float(c["primary_rule"]["lift"]),
            -float(c["primary_rule"]["support"]),
            c["canonical_product_id"],
        )
    )
    return {
        "matched_rule_count": matched_rule_count,
        "candidates": candidates,
    }
