"""Deterministic safe ingredient substitutions (category, dietary, price, and unit aligned — never MBA co-occurrence)."""

from __future__ import annotations

from typing import List, Optional

from .normalization import resolve_concept
from .schemas import CatalogProductSummary
from .matching import search_catalogue_products


def find_safe_substitutes(
    query_or_sku: str,
    catalogue: List[CatalogProductSummary],
    dietary_preferences: Optional[List[str]] = None,
    max_price: Optional[float] = None,
    limit: int = 4,
) -> List[CatalogProductSummary]:
    """
    Return safe category/unit/dietary-compatible substitutes for an unavailable or over-budget product.
    Never uses MBA co-occurrence rules as product substitutes.
    """
    prefs = dietary_preferences or []
    canonical, rule = resolve_concept(query_or_sku)

    source_prod: Optional[CatalogProductSummary] = None
    for prod in catalogue:
        if prod.sku and prod.sku.lower() == query_or_sku.strip().lower():
            source_prod = prod
            canonical, rule = resolve_concept(prod.name)
            break

    candidates = search_catalogue_products(
        source_prod.name if source_prod else query_or_sku,
        catalogue,
        dietary_preferences=prefs,
        limit=limit + 4,
    )

    # Also allow same-subcategory substitutes if concept had only 1 SKU (e.g., Paneer / Flours / Oils)
    if source_prod and source_prod.subcategory:
        for prod in catalogue:
            if (
                prod.active
                and prod.stockQuantity > 0
                and prod.sku != source_prod.sku
                and prod.subcategory == source_prod.subcategory
                and all(c.sku != prod.sku for c in candidates)
            ):
                candidates.append(prod)

    filtered: List[CatalogProductSummary] = []
    for cand in candidates:
        if source_prod and cand.sku == source_prod.sku:
            continue
        if max_price is not None and cand.price > max_price:
            continue
        if rule and rule.blocked_subcategories and (cand.subcategory or "") in rule.blocked_subcategories:
            continue
        filtered.append(cand)
        if len(filtered) >= limit:
            break
    return filtered
