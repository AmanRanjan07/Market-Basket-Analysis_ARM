"""Deterministic catalogue-grounded product & ingredient matcher (no hallucinated SKUs/prices)."""

from __future__ import annotations

from decimal import Decimal
from typing import Dict, Iterable, List, Optional, Set, Tuple

from .normalization import (
    CONCEPT_RULES,
    ConceptRule,
    is_food_compatible,
    normalize_text,
    resolve_concept,
)
from .schemas import CatalogProductSummary, IngredientDemand, MatchedIngredientLine
from .units import UNIT_SPECS, compute_pack_plan, format_base_quantity, parse_quantity_string

MIN_MATCH_SCORE = 0.42

CONFIDENTIAL_PRODUCT_KEYS = {
    "costPrice",
    "cost_price",
    "costPriceSource",
    "cost_price_source",
    "margin",
    "marginPct",
    "wholesalePrice",
}


def sanitize_product_record(raw: Dict) -> CatalogProductSummary:
    """Convert raw Spring Boot or local catalogue JSON record into redacted CatalogProductSummary."""
    cat_obj = raw.get("category")
    category_slug = raw.get("categorySlug")
    category_name = raw.get("categoryName")
    if isinstance(cat_obj, dict):
        category_slug = category_slug or cat_obj.get("slug")
        category_name = category_name or cat_obj.get("name")

    raw_tags = raw.get("dietaryTags") or []
    if isinstance(raw_tags, str):
        dietary_tags = [t.strip().upper() for t in raw_tags.split(",") if t.strip()]
    elif isinstance(raw_tags, list):
        dietary_tags = [str(t).strip().upper() for t in raw_tags if str(t).strip()]
    else:
        dietary_tags = []

    pkg_qty = raw.get("packageQty")
    pkg_unit = raw.get("packageUnit")
    unit_text = str(raw.get("unit") or "").strip()
    if (pkg_qty is None or not pkg_unit) and unit_text:
        parsed = parse_quantity_string(unit_text)
        if parsed:
            pkg_qty = float(parsed[0])
            pkg_unit = parsed[1].base_unit if parsed[1].family in {"COUNT"} else unit_text.split()[-1]

    return CatalogProductSummary(
        id=raw.get("id"),
        sku=raw.get("sku") or raw.get("product_id"),
        name=str(raw.get("name") or raw.get("product_name") or "").strip(),
        slug=raw.get("slug"),
        categorySlug=category_slug,
        categoryName=category_name,
        subcategory=raw.get("subcategory"),
        brand=raw.get("brand"),
        price=round(float(raw.get("price") or 0.0), 2),
        unit=unit_text,
        packageQty=float(pkg_qty) if pkg_qty is not None else None,
        packageUnit=str(pkg_unit) if pkg_unit else None,
        stockQuantity=int(raw.get("stockQuantity") if raw.get("stockQuantity") is not None else 0),
        imageUrl=raw.get("imageUrl"),
        active=bool(raw.get("active", True)),
        dietaryTags=dietary_tags,
        provenance=raw.get("provenance"),
    )


def aggregate_demands(demands: Iterable[IngredientDemand]) -> List[IngredientDemand]:
    """Merge compatible ingredient quantities across multi-dish plans before pack ceiling."""
    grouped: Dict[str, IngredientDemand] = {}
    order: List[str] = []

    for dem in demands:
        canonical, rule = resolve_concept(dem.normalizedConcept or dem.name)
        is_pantry = dem.isPantryStaple or (rule.default_pantry_staple if rule else False)
        key = canonical

        if key not in grouped:
            grouped[key] = dem.model_copy(
                update={
                    "normalizedConcept": canonical,
                    "isPantryStaple": is_pantry,
                    "freshOnly": dem.freshOnly or (rule.fresh_produce_only if rule else False),
                }
            )
            order.append(key)
            continue

        existing = grouped[key]
        existing_req = existing.required or dem.required
        # Attempt summing quantities within same unit dimension
        if (
            existing.quantityValue is not None
            and existing.quantityUnit
            and dem.quantityValue is not None
            and dem.quantityUnit
        ):
            s1 = UNIT_SPECS.get(existing.quantityUnit.lower())
            s2 = UNIT_SPECS.get(dem.quantityUnit.lower())
            if s1 and s2 and s1.family == s2.family:
                total_base = (
                    Decimal(str(existing.quantityValue)) * s1.factor_to_base
                    + Decimal(str(dem.quantityValue)) * s2.factor_to_base
                )
                grouped[key] = existing.model_copy(
                    update={
                        "required": existing_req,
                        "quantityValue": float(total_base),
                        "quantityUnit": s1.base_unit,
                        "displayQuantity": format_base_quantity(total_base, s1.base_unit),
                    }
                )
                continue
        grouped[key] = existing.model_copy(update={"required": existing_req})

    return [grouped[k] for k in order]


def _score_candidate(
    query_text: str,
    canonical: str,
    rule: Optional[ConceptRule],
    product: CatalogProductSummary,
    dietary_preferences: List[str],
    desired_qty: Optional[Decimal],
    desired_unit: Optional[str],
) -> Tuple[float, str, bool]:
    """Score candidate deterministically; returns (score, reason, unit_compatible)."""
    name_norm = normalize_text(product.name)
    sub_norm = (product.subcategory or "").strip()
    cat_norm = (product.categorySlug or "").strip()

    allow_non_food = rule.requires_non_food if rule else any(
        w in normalize_text(query_text) for w in ("soap", "shampoo", "detergent", "cleaner", "foil", "hair oil", "dishwash")
    )
    if not allow_non_food and not is_food_compatible(product.dietaryTags, dietary_preferences, product.categorySlug):
        return 0.0, "Filtered by food/dietary safety", False

    # Enforce negative equivalence & blocked subcategory/term guards
    if rule:
        if rule.blocked_subcategories and sub_norm in rule.blocked_subcategories:
            return 0.0, f"Blocked subcategory '{sub_norm}' for {canonical}", False
        if rule.blocked_terms and any(bt in name_norm for bt in rule.blocked_terms):
            return 0.0, f"Blocked non-equivalent product '{product.name}'", False
        if rule.allowed_categories and cat_norm and cat_norm not in rule.allowed_categories:
            return 0.0, f"Outside allowed category for {canonical}", False
        if rule.allowed_subcategories and sub_norm and sub_norm not in rule.allowed_subcategories:
            return 0.0, f"Outside allowed subcategory for {canonical}", False

    # Unit compatibility guard (do not silently convert mass<->volume or accept mismatched dimensions)
    pack_qty_dec = Decimal(str(product.packageQty)) if product.packageQty is not None else None
    pack_plan = compute_pack_plan(desired_qty, desired_unit, pack_qty_dec, product.packageUnit)
    if not pack_plan.compatible:
        return 0.0, pack_plan.reason, False

    score = 0.0
    reasons: List[str] = []

    if rule:
        token_matched = False
        for idx, tok in enumerate(rule.search_tokens):
            if tok in name_norm:
                score += max(0.32 - idx * 0.04, 0.18)
                reasons.append(f"matched '{tok}'")
                token_matched = True
                break

        if not token_matched:
            syn_hit = any(s in name_norm for s in rule.synonyms)
            if syn_hit:
                score += 0.28
                reasons.append("synonym match")
                token_matched = True

        if not token_matched:
            return 0.0, f"No name/synonym match for {canonical}", True

        # Specific query-token refinement (distinguishes e.g. 'sona masoori' vs 'basmati' inside 'rice')
        q_norm = normalize_text(query_text)
        stop_mods = {"fresh", "powder", "whole", "pack", "refined", "cooking", "aged", "daily", "plain"}
        q_specific = [w for w in q_norm.split() if len(w) >= 2 and w not in stop_mods]
        name_words = set(name_norm.split())
        if q_specific:
            spec_hits = sum(1 for w in q_specific if w in name_words)
            score += 0.20 * (spec_hits / len(q_specific))

        if rule.allowed_categories and cat_norm in rule.allowed_categories:
            score += 0.25
        if rule.allowed_subcategories and sub_norm in rule.allowed_subcategories:
            score += 0.25
            reasons.append(f"exact subcategory '{sub_norm}'")
    else:
        q_tokens = [t for t in normalize_text(query_text).split() if len(t) >= 2]
        if not q_tokens:
            return 0.0, "Empty query tokens", True
        name_tokens = set(name_norm.split())
        overlap = sum(1 for t in q_tokens if t in name_tokens)
        sub_tokens = set(normalize_text(sub_norm).split())
        cat_tokens = set(normalize_text(product.categoryName or "").split())

        if overlap == 0 and not (set(q_tokens) & (sub_tokens | cat_tokens)):
            return 0.0, "Zero token overlap", True

        score += 0.55 * (overlap / len(q_tokens))
        if normalize_text(query_text) in name_norm:
            score += 0.28
            reasons.append("exact phrase overlap")
        elif overlap > 0:
            reasons.append(f"token overlap ({overlap}/{len(q_tokens)})")
        if set(q_tokens) & sub_tokens:
            score += 0.18
            reasons.append(f"subcategory '{sub_norm}'")

    # Prefer smaller sufficient pack sizes when culinary quantity is small to prevent oversized waste
    if desired_qty is not None and desired_unit and product.packageQty and product.packageUnit:
        if pack_plan.pack_count == 1:
            score += 0.07
        score -= min(0.08, 0.002 * float(product.price) / 10.0)

    return round(min(score, 1.0), 4), ", ".join(reasons) or "catalogue match", True


def match_ingredient(
    demand: IngredientDemand,
    catalogue: List[CatalogProductSummary],
    dietary_preferences: Optional[List[str]] = None,
    excluded_concepts: Optional[Set[str]] = None,
    default_packs: int = 1,
) -> MatchedIngredientLine:
    """Ground one ingredient demand deterministically against active in-stock catalogue SKUs."""
    prefs = dietary_preferences or []
    excluded = excluded_concepts or set()

    canonical, rule = resolve_concept(demand.normalizedConcept or demand.name)
    is_pantry = demand.isPantryStaple or (rule.default_pantry_staple if rule else False)

    if canonical in excluded or normalize_text(demand.name) in excluded:
        return MatchedIngredientLine(
            ingredientName=demand.name,
            normalizedConcept=canonical,
            recipeQuantity=demand.displayQuantity,
            required=demand.required,
            isPantryStaple=is_pantry,
            excludedByUser=True,
            matchStatus="EXCLUDED_PANTRY",
            matchReason="Excluded by customer pantry confirmation",
            similarityScore=1.0,
            selected=False,
            packQuantity=0,
            lineCost=0.0,
        )

    req_qty_dec = Decimal(str(demand.quantityValue)) if demand.quantityValue is not None else None
    req_unit = demand.quantityUnit
    if (req_qty_dec is None or not req_unit) and demand.displayQuantity:
        parsed = parse_quantity_string(demand.displayQuantity)
        if parsed:
            req_qty_dec, spec = parsed
            req_unit = demand.displayQuantity.strip().split()[-1] if " " in demand.displayQuantity.strip() else spec.base_unit

    active_candidates: List[Tuple[float, CatalogProductSummary, str]] = []
    inactive_or_oos_hits: List[CatalogProductSummary] = []

    for prod in catalogue:
        score, reason, _ = _score_candidate(
            demand.name,
            canonical,
            rule,
            prod,
            prefs,
            req_qty_dec,
            req_unit,
        )
        if score < MIN_MATCH_SCORE:
            continue
        if not prod.active or prod.stockQuantity <= 0:
            inactive_or_oos_hits.append(prod)
            continue
        active_candidates.append((score, prod, reason))

    if not active_candidates:
        if inactive_or_oos_hits:
            return MatchedIngredientLine(
                ingredientName=demand.name,
                normalizedConcept=canonical,
                recipeQuantity=demand.displayQuantity,
                required=demand.required,
                isPantryStaple=is_pantry,
                matchStatus="OUT_OF_STOCK",
                matchReason=f"'{inactive_or_oos_hits[0].name}' is currently out of stock or inactive",
                similarityScore=0.0,
                matchedProduct=None,
                selected=False,
                packQuantity=0,
                pricePerPack=None,
                lineCost=0.0,
                inStock=False,
            )
        return MatchedIngredientLine(
            ingredientName=demand.name,
            normalizedConcept=canonical,
            recipeQuantity=demand.displayQuantity,
            required=demand.required,
            isPantryStaple=is_pantry,
            matchStatus="UNMATCHED",
            matchReason="Not available in current BasketIQ catalogue",
            similarityScore=0.0,
            matchedProduct=None,
            selected=False,
            packQuantity=0,
            pricePerPack=None,
            lineCost=0.0,
            inStock=False,
        )

    active_candidates.sort(key=lambda row: (-row[0], row[1].price, row[1].id or 0))
    best_score, best_prod, best_reason = active_candidates[0]
    alternatives = [row[1] for row in active_candidates[1:3]]

    pack_plan = compute_pack_plan(
        req_qty_dec,
        req_unit,
        Decimal(str(best_prod.packageQty)) if best_prod.packageQty is not None else None,
        best_prod.packageUnit,
        default_packs=default_packs,
    )
    pack_qty = max(1, pack_plan.pack_count)
    # Clamp to stockQuantity if stock < pack_qty? Never exceed stockQuantity
    if pack_qty > best_prod.stockQuantity:
        pack_qty = best_prod.stockQuantity
    line_cost = round(float(Decimal(str(best_prod.price)) * Decimal(pack_qty)), 2)

    return MatchedIngredientLine(
        ingredientName=demand.name,
        normalizedConcept=canonical,
        recipeQuantity=demand.displayQuantity,
        required=demand.required,
        isPantryStaple=is_pantry,
        matchStatus="MATCHED",
        matchReason=f"{best_reason} ({pack_plan.reason})",
        similarityScore=best_score,
        matchedProduct=best_prod,
        selected=True,
        packQuantity=pack_qty,
        packDescription=pack_plan.total_supplied_display,
        unusedQuantity=pack_plan.unused_display,
        pricePerPack=best_prod.price,
        lineCost=line_cost,
        inStock=True,
        alternatives=alternatives,
    )


def search_catalogue_products(
    query: str,
    catalogue: List[CatalogProductSummary],
    dietary_preferences: Optional[List[str]] = None,
    limit: int = 5,
) -> List[CatalogProductSummary]:
    """Search active, in-stock catalogue products deterministically using BasketIQ normalization."""
    prefs = dietary_preferences or []
    canonical, rule = resolve_concept(query)
    scored: List[Tuple[float, CatalogProductSummary]] = []
    for prod in catalogue:
        if not prod.active or prod.stockQuantity <= 0:
            continue
        score, _, _ = _score_candidate(query, canonical, rule, prod, prefs, None, None)
        if score >= 0.35:
            scored.append((score, prod))
    scored.sort(key=lambda row: (-row[0], row[1].price, row[1].id or 0))
    return [row[1] for row in scored[:limit]]
