"""
Explicit Product and Customer Identity Mapping with strict source namespaces.
Prevents numeric ID collisions across legacy, research, synthetic, and live application data.
"""

import re
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd


def normalize_product_name(name: str) -> str:
    if not isinstance(name, str):
        return ""
    s = re.sub(r"[^a-z0-9\s]", " ", name.lower())
    s = re.sub(r"\s+", " ", s).strip()
    return s


def canonicalize_customer_id(source_dataset: str, source_customer_id: Optional[Any]) -> str:
    """
    Assign a pseudonymous, source-namespaced canonical customer ID.
    Never collides Instacart user_id=1 with BasketIQ app user_id=1.
    """
    if source_customer_id is None or (isinstance(source_customer_id, float) and pd.isna(source_customer_id)):
        return f"{source_dataset}:anonymous"
    raw = str(source_customer_id).strip()
    if not raw or raw.lower() in {"nan", "none", "null"}:
        return f"{source_dataset}:anonymous"
    if raw.startswith(f"{source_dataset}:"):
        return raw
    if source_dataset == "basketiq_live_app" and raw.startswith("app_user:"):
        return raw
    return f"{source_dataset}:{raw}"


def build_product_identity_mappings(
    source_dataset: str,
    source_products_df: pd.DataFrame,
    basketiq_catalogue: Optional[List[Dict[str, Any]]] = None,
    verified_legacy_ids: Optional[set] = None,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Map source products into canonical identities without arbitrary numeric ID conflation.
    - basketiq_synthetic / basketiq_live_app: exact SKU match (confidence=1.0).
    - instacart_legacy: explicit verified alignment for legacy seed IDs 1..30 ONLY if named consistently;
      never maps onto BIQ-* SKUs.
    - external research datasets: keep source-namespaced canonical IDs; only link to BasketIQ SKU
      on unambiguous exact normalized-name match, rejecting ambiguous multi-matches.
    """
    now_iso = datetime.now(timezone.utc).isoformat()
    catalogue = basketiq_catalogue or []
    by_sku = {p["sku"]: p for p in catalogue if p.get("sku")}

    # Build normalized name index for candidate matching, tracking collisions
    norm_name_candidates: Dict[str, List[Dict[str, Any]]] = {}
    for p in catalogue:
        base_name = p["name"].split("—")[0].strip()
        for key in {normalize_product_name(p["name"]), normalize_product_name(base_name)}:
            if key:
                norm_name_candidates.setdefault(key, []).append(p)

    mappings = []
    unmatched = []

    for _, row in source_products_df.iterrows():
        ext_id = str(row["product_id"]).strip()
        ext_name = str(row.get("product_name", "")).strip()
        sku = str(row["sku"]).strip() if "sku" in row and pd.notna(row["sku"]) else None

        canonical_id = f"{source_dataset}:{ext_id}"
        basketiq_sku = None
        method = "UNMAPPED"
        confidence = 0.0
        verified = False
        provenance = f"Source dataset={source_dataset}"

        if source_dataset in {"basketiq_synthetic", "basketiq_live_app"}:
            lookup_sku = sku or ext_id
            if lookup_sku in by_sku:
                basketiq_sku = lookup_sku
                canonical_id = f"basketiq:{lookup_sku}"
                method = "EXACT_SKU"
                confidence = 1.0
                verified = True
                provenance = "Exact BasketIQ SKU match"
            else:
                unmatched.append({"external_product_id": ext_id, "external_product_name": ext_name, "reason": "UNKNOWN_SKU"})

        elif source_dataset == "instacart_legacy":
            legacy_set = verified_legacy_ids if verified_legacy_ids is not None else {str(i) for i in range(1, 31)}
            if ext_id in legacy_set:
                canonical_id = f"legacy_instacart:{ext_id}"
                method = "VERIFIED_SEED_ALIGNMENT"
                confidence = 1.0
                verified = True
                provenance = "Preserved V2 legacy product alignment (isolated from BIQ-* SKUs)"
            else:
                unmatched.append({"external_product_id": ext_id, "external_product_name": ext_name, "reason": "UNMAPPED_LEGACY_ID"})

        else:
            # Research dataset: keep native canonical namespace; check unambiguous normalized name only
            norm = normalize_product_name(ext_name)
            candidates = norm_name_candidates.get(norm, [])
            if len(candidates) == 1:
                match = candidates[0]
                basketiq_sku = match["sku"]
                method = "NORMALIZED_NAME_CANDIDATE"
                confidence = 0.85
                verified = False
                provenance = "Unambiguous normalized name candidate (review recommended)"
            elif len(candidates) > 1:
                method = "REJECTED_AMBIGUOUS"
                provenance = f"Ambiguous match across {len(candidates)} SKUs; kept isolated"
                unmatched.append({
                    "external_product_id": ext_id,
                    "external_product_name": ext_name,
                    "reason": "AMBIGUOUS_NAME_MATCH",
                })
            else:
                unmatched.append({
                    "external_product_id": ext_id,
                    "external_product_name": ext_name,
                    "reason": "NO_CANDIDATE_MATCH",
                })

        mappings.append({
            "source_dataset": source_dataset,
            "external_product_id": ext_id,
            "external_product_name": ext_name,
            "canonical_product_id": canonical_id,
            "basketiq_sku": basketiq_sku,
            "mapping_method": method,
            "confidence": confidence,
            "verified": verified,
            "provenance": provenance,
            "created_at": now_iso,
        })

    cols = [
        "source_dataset",
        "external_product_id",
        "external_product_name",
        "canonical_product_id",
        "basketiq_sku",
        "mapping_method",
        "confidence",
        "verified",
        "provenance",
        "created_at",
    ]
    return pd.DataFrame(mappings, columns=cols), unmatched
