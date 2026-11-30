"""
Strict Training-Only Data Loader for Phase 5 Customer & Temporal Intelligence.
Reuses Phase 3 canonical transactions and split manifests while preserving provenance & hashes.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from .config import (
    ALLOWED_DATASETS,
    DEFAULT_CATALOGUE_PATH,
    DEFAULT_PROCESSED_ROOT,
    TIMEZONE_POLICY,
    map_hour_to_period,
    map_month_to_season,
    validate_dataset_id,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class LoadedIntelligenceData:
    dataset_id: str
    provenance: Dict[str, Any]
    is_synthetic: bool
    has_calendar_dates: bool
    has_monetary: bool
    rfm_capability: str
    split_strategy: str
    training_cutoff_timestamp: Optional[str]
    input_dataset_hash: str
    training_split_hash: str
    total_training_transactions: int
    total_training_customers: int
    test_transactions_excluded: int
    items_df: pd.DataFrame
    orders_df: pd.DataFrame
    product_lookup: Dict[str, Dict[str, Any]]
    category_lookup: Dict[str, str]


def _load_catalogue_maps(catalogue_path: Optional[Path] = DEFAULT_CATALOGUE_PATH):
    by_sku: Dict[str, Dict[str, Any]] = {}
    cat_names: Dict[str, str] = {}
    if catalogue_path and Path(catalogue_path).exists():
        raw = json.loads(Path(catalogue_path).read_text(encoding="utf-8"))
        for c in raw.get("categories", []):
            slug = c.get("slug")
            if slug and c.get("name"):
                cat_names[slug] = c["name"]
        for p in raw.get("products", []):
            sku = p.get("sku")
            if sku:
                by_sku[sku] = p
    return by_sku, cat_names


def load_training_intelligence_data(
    dataset_id: str,
    processed_root: Path = DEFAULT_PROCESSED_ROOT,
    catalogue_path: Optional[Path] = DEFAULT_CATALOGUE_PATH,
    max_transactions: Optional[int] = None,
) -> LoadedIntelligenceData:
    """
    Load strictly TRAINING transactions from Phase 3 processed outputs.
    Refuses test transactions, checks train/test disjointness, and resolves categories cleanly.
    """
    ds_id = validate_dataset_id(dataset_id)
    folder = ALLOWED_DATASETS.get(ds_id, f"{ds_id}_clean")
    pdir = Path(processed_root) / folder

    tx_path = pdir / "cleaned_transactions.csv"
    split_path = pdir / "split_manifest.json"
    manifest_path = pdir / "dataset_manifest.json"
    products_path = pdir / "cleaned_products.csv"

    for req in (tx_path, split_path, manifest_path):
        if not req.exists():
            raise FileNotFoundError(f"Required Phase 3 processed artifact missing: {req}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    split_manifest = json.loads(split_path.read_text(encoding="utf-8"))
    train_ids = set(split_manifest.get("train_transaction_ids", []))
    test_ids = set(split_manifest.get("test_transaction_ids", []))
    if train_ids.intersection(test_ids):
        raise ValueError("Data leakage detected: overlapping train and test transaction IDs")

    df = pd.read_csv(tx_path)
    df = df[df["canonical_transaction_id"].isin(train_ids) & ~df["canonical_transaction_id"].isin(test_ids)].copy()

    if max_transactions is not None and max_transactions > 0:
        keep = set(sorted(df["canonical_transaction_id"].unique())[:max_transactions])
        df = df[df["canonical_transaction_id"].isin(keep)].copy()

    # Enrich product and category lookup cleanly without inventing unavailable fields
    cat_by_sku, cat_name_by_slug = _load_catalogue_maps(catalogue_path)
    product_lookup: Dict[str, Dict[str, Any]] = {}
    category_lookup: Dict[str, str] = dict(cat_name_by_slug)

    if products_path.exists():
        pdf = pd.read_csv(products_path)
        for _, r in pdf.iterrows():
            raw_pid = str(r.get("product_id", "")).strip()
            pname = str(r.get("product_name", raw_pid)).strip()
            sku = str(r["sku"]).strip() if "sku" in pdf.columns and pd.notna(r.get("sku")) else None
            cinfo = cat_by_sku.get(sku or raw_pid, {})
            cid = f"basketiq:{sku}" if sku else f"legacy_instacart:{raw_pid}"
            cslug = str(r.get("category_slug")) if "category_slug" in pdf.columns and pd.notna(r.get("category_slug")) else cinfo.get("categorySlug")
            cname = (
                str(r.get("category_name")) if "category_name" in pdf.columns and pd.notna(r.get("category_name"))
                else cat_name_by_slug.get(cslug or "")
            )
            if not cslug and "department_id" in pdf.columns and pd.notna(r.get("department_id")):
                cslug = f"legacy_dept_{int(r['department_id'])}"
                cname = f"Legacy Dept {int(r['department_id'])}"
            product_lookup[cid] = {
                "canonical_product_id": cid,
                "sku": sku,
                "product_name": cinfo.get("name") or pname,
                "category_slug": cslug or "uncategorized",
                "category_name": cname or cslug or "Uncategorized",
            }
            if cslug:
                category_lookup[cslug] = cname or cslug

    df["product_name"] = df["canonical_product_id"].map(lambda c: product_lookup.get(c, {}).get("product_name", c))
    df["category_slug"] = df["canonical_product_id"].map(lambda c: product_lookup.get(c, {}).get("category_slug", "uncategorized"))
    df["category_name"] = df["canonical_product_id"].map(lambda c: product_lookup.get(c, {}).get("category_name", "Uncategorized"))

    # Parse monetary & timestamps strictly from source data
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1.0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    has_monetary = bool(df["unit_price"].notna().any() and df["quantity"].notna().any())
    df["line_total"] = df["quantity"] * df["unit_price"] if has_monetary else pd.Series([None] * len(df), index=df.index, dtype="object")

    has_calendar = bool(manifest.get("provenance", {}).get("has_calendar_dates", False) and df["transaction_timestamp"].notna().any())
    if has_calendar:
        ts_utc = pd.to_datetime(df["transaction_timestamp"], errors="coerce", utc=True)
        ts_local = ts_utc.dt.tz_convert(TIMEZONE_POLICY)
        df["_ts_utc"] = ts_utc
        df["derived_date"] = ts_local.dt.strftime("%Y-%m-%d")
        df["derived_month"] = ts_local.dt.month.astype(int)
        df["derived_quarter"] = ts_local.dt.quarter.astype(int)
        df["derived_year"] = ts_local.dt.year.astype(int)
        df["day_of_week"] = ts_local.dt.day_of_week.astype(int)
        df["hour_of_day"] = ts_local.dt.hour.astype(int)
        df["is_weekend"] = df["day_of_week"].isin([5, 6])
        df["season"] = df["derived_month"].map(map_month_to_season)
        cutoff_ts = ts_utc.max().isoformat() if ts_utc.notna().any() else split_manifest.get("cutoff_timestamp")
    else:
        df["_ts_utc"] = pd.NaT
        df["derived_date"] = None
        df["derived_month"] = None
        df["derived_quarter"] = None
        df["derived_year"] = None
        df["day_of_week"] = pd.to_numeric(df["day_of_week"], errors="coerce").astype("Int64")
        df["hour_of_day"] = pd.to_numeric(df["hour_of_day"], errors="coerce").astype("Int64")
        df["is_weekend"] = None
        df["season"] = None
        cutoff_ts = None

    df["shopping_period"] = df["hour_of_day"].map(lambda h: map_hour_to_period(int(h)) if pd.notna(h) else None)

    # Order-level aggregated frame (distinct canonical_transaction_id)
    agg_dict: Dict[str, Any] = {
        "canonical_customer_id": ("canonical_customer_id", "first"),
        "source_dataset": ("source_dataset", "first"),
        "basket_size": ("canonical_product_id", "nunique"),
        "total_units": ("quantity", "sum"),
        "distinct_categories": ("category_slug", "nunique"),
        "order_sequence": ("order_sequence", "first"),
        "day_of_week": ("day_of_week", "first"),
        "hour_of_day": ("hour_of_day", "first"),
        "days_since_prior_order": ("days_since_prior_order", "first"),
        "shopping_period": ("shopping_period", "first"),
        "is_weekend": ("is_weekend", "first"),
        "derived_date": ("derived_date", "first"),
        "derived_month": ("derived_month", "first"),
        "derived_quarter": ("derived_quarter", "first"),
        "derived_year": ("derived_year", "first"),
        "season": ("season", "first"),
        "_ts_utc": ("_ts_utc", "first"),
        "transaction_timestamp": ("transaction_timestamp", "first"),
    }
    if has_monetary:
        agg_dict["order_total"] = ("line_total", "sum")

    orders_df = df.groupby("canonical_transaction_id", as_index=False).agg(**agg_dict)
    if not has_monetary:
        orders_df["order_total"] = None

    sorted_tx_ids = sorted(orders_df["canonical_transaction_id"].tolist())
    split_hash = sha256_text(json.dumps(sorted_tx_ids, separators=(",", ":")))
    rfm_cap = "FULL_RFM" if (has_calendar and has_monetary) else "PARTIAL_RF_BEHAVIOURAL"

    return LoadedIntelligenceData(
        dataset_id=ds_id,
        provenance=manifest.get("provenance", {"is_synthetic": True}),
        is_synthetic=bool(manifest.get("provenance", {}).get("is_synthetic", True)),
        has_calendar_dates=has_calendar,
        has_monetary=has_monetary,
        rfm_capability=rfm_cap,
        split_strategy=split_manifest.get("strategy", "UNKNOWN"),
        training_cutoff_timestamp=cutoff_ts,
        input_dataset_hash=sha256_file(tx_path),
        training_split_hash=split_hash,
        total_training_transactions=int(len(orders_df)),
        total_training_customers=int(orders_df["canonical_customer_id"].nunique()),
        test_transactions_excluded=len(test_ids),
        items_df=df,
        orders_df=orders_df,
        product_lookup=product_lookup,
        category_lookup=category_lookup,
    )
