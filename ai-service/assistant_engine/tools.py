"""Allowlisted tool registry and sanitized Spring Boot catalogue access."""

from __future__ import annotations

import json
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from .config import DEFAULT_CATALOGUE_JSON, get_backend_internal_url, get_internal_key
from .matching import CONFIDENTIAL_PRODUCT_KEYS, sanitize_product_record, search_catalogue_products
from .schemas import CatalogProductSummary, ToolCallTrace

logger = logging.getLogger(__name__)

ALLOWED_TOOL_NAMES = frozenset(
    {
        "fetch_catalogue_snapshot",
        "search_products",
        "get_product_by_sku",
        "get_cart_summary",
        "get_mba_recommendations",
        "explain_mba_recommendation",
        "validate_proposal",
    }
)


class ToolAccessDeniedError(PermissionError):
    """Raised when an unallowlisted or privileged tool invocation is attempted."""


def strip_confidential_fields(obj: Any) -> Any:
    """Recursively strip costPrice, margin, and internal secrets from tool outputs."""
    if isinstance(obj, dict):
        return {
            k: strip_confidential_fields(v)
            for k, v in obj.items()
            if k not in CONFIDENTIAL_PRODUCT_KEYS
        }
    if isinstance(obj, list):
        return [strip_confidential_fields(item) for item in obj]
    return obj


def load_local_catalogue_fixture(storefront_only: bool = False) -> List[CatalogProductSummary]:
    """Load BasketIQ catalogue JSON cleanly for offline evaluation/unit fixtures only."""
    if not DEFAULT_CATALOGUE_JSON.exists():
        return []
    raw = json.loads(DEFAULT_CATALOGUE_JSON.read_text(encoding="utf-8"))
    cat_lookup = {c["slug"]: c["name"] for c in raw.get("categories", [])}
    products: List[CatalogProductSummary] = []
    for idx, prod in enumerate(raw.get("products", []), start=1):
        if storefront_only and (not prod.get("active", True) or not prod.get("storefrontVisible", True)):
            continue
        enriched = dict(prod)
        enriched.setdefault("id", idx)
        enriched["categoryName"] = cat_lookup.get(prod.get("categorySlug"), prod.get("categorySlug"))
        products.append(sanitize_product_record(strip_confidential_fields(enriched)))
    return products


class AllowlistedToolRegistry:
    """Strict read-only / planning tool facade over Spring Boot and Phase 6 MBA."""

    def __init__(
        self,
        catalogue_fetcher: Optional[Callable[[], List[CatalogProductSummary]]] = None,
        legacy_search_hook: Optional[Callable[[str, int], List[Dict[str, Any]]]] = None,
    ) -> None:
        self._catalogue_fetcher = catalogue_fetcher
        self._legacy_search_hook = legacy_search_hook

    def assert_allowed(self, tool_name: str) -> None:
        if tool_name not in ALLOWED_TOOL_NAMES:
            raise ToolAccessDeniedError(f"Tool '{tool_name}' is not in BasketIQ allowlist.")

    def fetch_catalogue(
        self,
        queries_hint: Optional[List[str]] = None,
        catalogue_override: Optional[List[CatalogProductSummary]] = None,
    ) -> Tuple[List[CatalogProductSummary], ToolCallTrace]:
        t0 = time.perf_counter()
        self.assert_allowed("fetch_catalogue_snapshot")

        if catalogue_override is not None:
            dur = round((time.perf_counter() - t0) * 1000, 2)
            return catalogue_override, ToolCallTrace(
                tool="fetch_catalogue_snapshot",
                status="OK" if catalogue_override else "EMPTY",
                durationMs=dur,
                itemCount=len(catalogue_override),
            )

        if self._catalogue_fetcher is not None:
            items = self._catalogue_fetcher()
            dur = round((time.perf_counter() - t0) * 1000, 2)
            return items, ToolCallTrace(
                tool="fetch_catalogue_snapshot",
                status="OK" if items else "EMPTY",
                durationMs=dur,
                itemCount=len(items),
            )

        internal_key = get_internal_key()
        if internal_key:
            url = f"{get_backend_internal_url()}/products/catalogue"
            headers = {"X-Internal-Secret": internal_key}
            try:
                with httpx.Client(timeout=httpx.Timeout(1.5, connect=0.4)) as client:
                    resp = client.get(url, headers=headers)
                    if resp.status_code == 200:
                        rows = resp.json().get("data", [])
                        sanitized = [
                            sanitize_product_record(strip_confidential_fields(row))
                            for row in rows
                            if isinstance(row, dict)
                        ]
                        dur = round((time.perf_counter() - t0) * 1000, 2)
                        return sanitized, ToolCallTrace(
                            tool="fetch_catalogue_snapshot",
                            status="OK" if sanitized else "EMPTY",
                            durationMs=dur,
                            itemCount=len(sanitized),
                        )
            except Exception as exc:
                logger.debug("Live internal catalogue snapshot unavailable: %s", type(exc).__name__)

        # Backward-compatible query search hook (supports legacy mocked search_store_catalog tests)
        if self._legacy_search_hook and queries_hint:
            seen_ids = set()
            collected: List[CatalogProductSummary] = []
            for q in queries_hint[:10]:
                rows = self._legacy_search_hook(q, 5) or []
                for r in rows:
                    if not isinstance(r, dict):
                        continue
                    rec = sanitize_product_record(strip_confidential_fields(r))
                    key = rec.sku or rec.id or rec.name
                    if key not in seen_ids:
                        seen_ids.add(key)
                        collected.append(rec)
            dur = round((time.perf_counter() - t0) * 1000, 2)
            return collected, ToolCallTrace(
                tool="search_products",
                status="OK" if collected else "EMPTY",
                durationMs=dur,
                itemCount=len(collected),
            )

        dur = round((time.perf_counter() - t0) * 1000, 2)
        return [], ToolCallTrace(tool="fetch_catalogue_snapshot", status="EMPTY", durationMs=dur, itemCount=0)

    def search_products(
        self,
        query: str,
        catalogue: List[CatalogProductSummary],
        dietary_preferences: Optional[List[str]] = None,
        limit: int = 5,
    ) -> Tuple[List[CatalogProductSummary], ToolCallTrace]:
        t0 = time.perf_counter()
        self.assert_allowed("search_products")
        hits = search_catalogue_products(query, catalogue, dietary_preferences=dietary_preferences, limit=limit)
        dur = round((time.perf_counter() - t0) * 1000, 2)
        return hits, ToolCallTrace(
            tool="search_products",
            status="OK" if hits else "EMPTY",
            durationMs=dur,
            itemCount=len(hits),
        )

    def get_product_by_sku(
        self,
        sku: str,
        catalogue: List[CatalogProductSummary],
    ) -> Tuple[Optional[CatalogProductSummary], ToolCallTrace]:
        t0 = time.perf_counter()
        self.assert_allowed("get_product_by_sku")
        target = (sku or "").strip().lower()
        found = next((p for p in catalogue if p.sku and p.sku.lower() == target), None)
        dur = round((time.perf_counter() - t0) * 1000, 2)
        return found, ToolCallTrace(
            tool="get_product_by_sku",
            status="OK" if found else "EMPTY",
            durationMs=dur,
            itemCount=1 if found else 0,
        )
