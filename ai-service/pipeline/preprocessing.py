"""
Reproducible Transaction Data Preprocessing Pipeline for BasketIQ Phase 3.
Supports:
  - Dataset A: Legacy Instacart-format CSVs (ai-service/dataset/)
  - Dataset C: BasketIQ Synthetic CSVs (data/processed/basketiq_synthetic/)
  - Dataset B: Public Research CSVs (Instacart or UCI format)
  - Dataset D: Live BasketIQ MySQL Order Bridge JSON
"""

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd

from .schemas import (
    ALLOWED_STATUSES,
    CANONICAL_COLUMNS,
    COMPLETED_STATUSES,
    EXCLUDED_STATUSES,
    SUPPORTED_CURRENCIES,
    TIMEZONE_POLICY,
)
from .provenance import describe_provenance, sha256_file
from .identity_mapping import canonicalize_customer_id, build_product_identity_mappings
from .baskets import build_baskets
from .splits import build_train_test_splits


def _atomic_write_text(target_path: Path, text: str) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, target_path)


def _atomic_write_csv(df: pd.DataFrame, target_path: Path) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    df.to_csv(tmp_path, index=False)
    os.replace(tmp_path, target_path)


def _derive_time_of_day_period(hour: Optional[float]) -> Optional[str]:
    if hour is None or pd.isna(hour):
        return None
    h = int(hour)
    if 5 <= h < 12:
        return "MORNING"
    if 12 <= h < 17:
        return "AFTERNOON"
    if 17 <= h < 21:
        return "EVENING"
    return "NIGHT"


def _add_temporal_columns(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    df = df.copy()
    has_ts = df["transaction_timestamp"].notna().any()
    if has_ts:
        parsed = pd.to_datetime(df["transaction_timestamp"], errors="coerce", utc=True)
        local_ts = parsed.dt.tz_convert(TIMEZONE_POLICY)
        df["derived_date"] = local_ts.dt.strftime("%Y-%m-%d")
        df["derived_month"] = local_ts.dt.month
        df["derived_quarter"] = local_ts.dt.quarter
        # Fill day_of_week / hour_of_day from timestamp when missing
        missing_dow = df["day_of_week"].isna() & local_ts.notna()
        df.loc[missing_dow, "day_of_week"] = local_ts.loc[missing_dow].dt.day_of_week
        missing_hr = df["hour_of_day"].isna() & local_ts.notna()
        df.loc[missing_hr, "hour_of_day"] = local_ts.loc[missing_hr].dt.hour
        df["is_weekend"] = df["day_of_week"].isin([5, 6])
        temporal_coverage = {
            "has_calendar_dates": True,
            "timezone": TIMEZONE_POLICY,
            "min_timestamp": str(local_ts.min()) if local_ts.notna().any() else None,
            "max_timestamp": str(local_ts.max()) if local_ts.notna().any() else None,
        }
    else:
        df["derived_date"] = None
        df["derived_month"] = None
        df["derived_quarter"] = None
        df["is_weekend"] = pd.Series([None] * len(df), dtype="object")
        temporal_coverage = {
            "has_calendar_dates": False,
            "timezone": "NOT_APPLICABLE_RELATIVE_ONLY",
            "day_of_week_values": sorted([int(x) for x in df["day_of_week"].dropna().unique()]) if "day_of_week" in df else [],
            "hour_of_day_range": [
                int(df["hour_of_day"].min()) if df["hour_of_day"].notna().any() else None,
                int(df["hour_of_day"].max()) if df["hour_of_day"].notna().any() else None,
            ],
        }
    df["time_of_day_period"] = df["hour_of_day"].apply(_derive_time_of_day_period)
    return df, temporal_coverage


def preprocess_instacart_dataset(
    input_dir: Path,
    output_dir: Path,
    source_dataset: str = "instacart_legacy",
    basketiq_catalogue: Optional[List[Dict[str, Any]]] = None,
    max_orders: Optional[int] = None,
) -> Dict[str, Any]:
    """Preprocess Instacart-format CSVs (orders.csv, order_products__prior.csv, products.csv)."""
    t0 = time.perf_counter()
    input_dir = Path(input_dir)
    orders_path = input_dir / "orders.csv"
    prior_path = input_dir / "order_products__prior.csv"
    products_path = input_dir / "products.csv"

    for req_p in (orders_path, prior_path, products_path):
        if not req_p.exists():
            raise FileNotFoundError(f"Required input CSV missing: {req_p}")

    orders_df = pd.read_csv(orders_path)
    items_df = pd.read_csv(prior_path)
    products_df = pd.read_csv(products_path)

    req_order_cols = {"order_id", "user_id", "order_number", "order_dow", "order_hour_of_day"}
    req_item_cols = {"order_id", "product_id"}
    req_prod_cols = {"product_id", "product_name"}
    if not req_order_cols.issubset(orders_df.columns):
        raise ValueError(f"orders.csv missing required columns: {sorted(req_order_cols - set(orders_df.columns))}")
    if not req_item_cols.issubset(items_df.columns):
        raise ValueError(f"order_products__prior.csv missing required columns: {sorted(req_item_cols - set(items_df.columns))}")
    if not req_prod_cols.issubset(products_df.columns):
        raise ValueError(f"products.csv missing required columns: {sorted(req_prod_cols - set(products_df.columns))}")

    if max_orders is not None and max_orders > 0:
        keep_ids = set(orders_df["order_id"].head(max_orders))
        orders_df = orders_df[orders_df["order_id"].isin(keep_ids)].copy()
        items_df = items_df[items_df["order_id"].isin(keep_ids)].copy()

    # Check exact duplicate rows before merging
    exact_order_dups = int(orders_df.duplicated().sum())
    exact_item_dups = int(items_df.duplicated().sum())
    orders_df = orders_df.drop_duplicates().copy()
    items_df = items_df.drop_duplicates().copy()

    # Coerce numeric identifiers safely
    orders_df["_order_id_num"] = pd.to_numeric(orders_df["order_id"], errors="coerce")
    orders_df["_user_id_num"] = pd.to_numeric(orders_df["user_id"], errors="coerce")
    orders_df["_seq_num"] = pd.to_numeric(orders_df["order_number"], errors="coerce")
    orders_df["_dow_num"] = pd.to_numeric(orders_df["order_dow"], errors="coerce")
    orders_df["_hr_num"] = pd.to_numeric(orders_df["order_hour_of_day"], errors="coerce")
    orders_df["_dsp_num"] = pd.to_numeric(orders_df.get("days_since_prior_order", np.nan), errors="coerce")

    items_df["_order_id_num"] = pd.to_numeric(items_df["order_id"], errors="coerce")
    items_df["_prod_id_num"] = pd.to_numeric(items_df["product_id"], errors="coerce")

    valid_prod_ids = set(pd.to_numeric(products_df["product_id"], errors="coerce").dropna().astype(int))
    valid_order_ids = set(orders_df["_order_id_num"].dropna().astype(int))

    # Detect legacy anomalies transparently (retain & flag, do not fabricate)
    anomalies = {
        "order_number_1_nonzero_days_since_prior": int(
            ((orders_df["_seq_num"] == 1) & (orders_df["_dsp_num"].notna()) & (orders_df["_dsp_num"] != 0)).sum()
        ),
        "users_starting_above_order_number_1": int(
            (orders_df.groupby("_user_id_num")["_seq_num"].min() > 1).sum()
        ) if not orders_df.empty else 0,
        "order_number_1_reordered_items": 0,
    }

    quarantined: List[Dict[str, Any]] = []

    # Validate orders
    bad_order_mask = (
        orders_df["_order_id_num"].isna()
        | orders_df["_user_id_num"].isna()
        | orders_df["_seq_num"].isna()
        | (orders_df["_seq_num"] < 1)
        | orders_df["_dow_num"].isna()
        | (orders_df["_dow_num"] < 0)
        | (orders_df["_dow_num"] > 6)
        | orders_df["_hr_num"].isna()
        | (orders_df["_hr_num"] < 0)
        | (orders_df["_hr_num"] > 23)
    )
    for idx, r in orders_df[bad_order_mask].iterrows():
        quarantined.append({
            "source_table": "orders",
            "source_record_reference": f"orders_row_{idx}",
            "order_id": r.get("order_id"),
            "product_id": None,
            "reason_code": "INVALID_ORDER_FIELDS",
        })
    clean_orders = orders_df[~bad_order_mask].copy()
    valid_order_ids = set(clean_orders["_order_id_num"].astype(int))

    # Validate order items
    bad_item_reasons = []
    keep_item_mask = []
    for idx, r in items_df.iterrows():
        oid = r["_order_id_num"]
        pid = r["_prod_id_num"]
        reason = None
        if pd.isna(oid):
            reason = "MISSING_ORDER_ID"
        elif pd.isna(pid):
            reason = "MISSING_PRODUCT_ID"
        elif int(oid) not in valid_order_ids:
            reason = "ORPHAN_ORDER_ID"
        elif int(pid) not in valid_prod_ids:
            reason = "INVALID_PRODUCT_REFERENCE"
        if reason:
            quarantined.append({
                "source_table": "order_products",
                "source_record_reference": f"order_products_row_{idx}",
                "order_id": r.get("order_id"),
                "product_id": r.get("product_id"),
                "reason_code": reason,
            })
            keep_item_mask.append(False)
        else:
            keep_item_mask.append(True)

    clean_items = items_df[keep_item_mask].copy()

    # Aggregate repeated (order_id, product_id) items within an order as legitimate quantity > 1
    clean_items["_oid_int"] = clean_items["_order_id_num"].astype(int)
    clean_items["_pid_int"] = clean_items["_prod_id_num"].astype(int)
    repeated_pairs = int(clean_items.duplicated(subset=["_oid_int", "_pid_int"]).sum())
    if "reordered" in clean_items.columns:
        agg_items = clean_items.groupby(["_oid_int", "_pid_int"], as_index=False).agg(
            quantity=("_pid_int", "size"),
            reordered=("reordered", "max"),
        )
    else:
        agg_items = clean_items.groupby(["_oid_int", "_pid_int"], as_index=False).agg(
            quantity=("_pid_int", "size"),
        )
        agg_items["reordered"] = 0

    merged = agg_items.merge(
        clean_orders[["_order_id_num", "_user_id_num", "_seq_num", "_dow_num", "_hr_num", "_dsp_num"]],
        left_on="_oid_int",
        right_on="_order_id_num",
        how="inner",
    )

    if not merged.empty and "reordered" in merged.columns:
        anomalies["order_number_1_reordered_items"] = int(
            ((merged["_seq_num"] == 1) & (merged["reordered"] == 1)).sum()
        )

    # Map product identities cleanly (preserving legacy 1..30 isolation)
    mapping_df, unmatched_products = build_product_identity_mappings(
        source_dataset=source_dataset,
        source_products_df=products_df,
        basketiq_catalogue=basketiq_catalogue,
    )
    ext_to_canon = dict(zip(mapping_df["external_product_id"].astype(str), mapping_df["canonical_product_id"]))

    # Construct canonical dataframe
    canonical = pd.DataFrame({
        "source_dataset": source_dataset,
        "source_transaction_id": merged["_oid_int"].astype(str),
        "source_customer_id": merged["_user_id_num"].astype(int).astype(str),
        "source_product_id": merged["_pid_int"].astype(str),
        "canonical_transaction_id": source_dataset + ":" + merged["_oid_int"].astype(str),
        "canonical_customer_id": merged["_user_id_num"].astype(int).apply(lambda u: canonicalize_customer_id(source_dataset, u)),
        "canonical_product_id": merged["_pid_int"].astype(str).map(ext_to_canon),
        "quantity": merged["quantity"].astype(int),
        "unit_price": np.nan,
        "currency": "UNAVAILABLE",
        "cost_price": np.nan,
        "transaction_timestamp": None,
        "order_sequence": merged["_seq_num"].astype(int),
        "day_of_week": merged["_dow_num"].astype(int),
        "hour_of_day": merged["_hr_num"].astype(int),
        "days_since_prior_order": merged["_dsp_num"],
        "transaction_status": "UNKNOWN_UNAVAILABLE",
        "is_synthetic": describe_provenance(source_dataset)["is_synthetic"],
        "source_record_reference": merged["_oid_int"].astype(str) + "#" + merged["_pid_int"].astype(str),
    })

    return _finalize_preprocessing_outputs(
        canonical_df=canonical,
        products_df=products_df,
        mapping_df=mapping_df,
        unmatched_products=unmatched_products,
        quarantined=quarantined,
        source_dataset=source_dataset,
        output_dir=Path(output_dir),
        source_counts={
            "source_orders": int(len(orders_df) + exact_order_dups),
            "source_customers": int(orders_df["_user_id_num"].dropna().nunique()),
            "source_products": int(len(products_df)),
            "source_order_items": int(len(items_df) + exact_item_dups),
            "exact_duplicate_orders_removed": exact_order_dups,
            "exact_duplicate_items_removed": exact_item_dups,
            "repeated_order_product_aggregated": repeated_pairs,
            "missing_values_orders": {k: int(v) for k, v in orders_df.isna().sum().to_dict().items() if not k.startswith("_")},
            "missing_values_items": {k: int(v) for k, v in items_df.isna().sum().to_dict().items() if not k.startswith("_")},
            "legacy_anomalies": anomalies,
            "source_file_hashes": {
                "orders.csv": sha256_file(orders_path),
                "order_products__prior.csv": sha256_file(prior_path),
                "products.csv": sha256_file(products_path),
            },
        },
        elapsed_sec=time.perf_counter() - t0,
    )


def preprocess_canonical_csv_dataset(
    input_dir: Path,
    output_dir: Path,
    source_dataset: str = "basketiq_synthetic",
    basketiq_catalogue: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Preprocess BasketIQ synthetic or structured transaction CSVs (orders.csv, order_items.csv, products.csv)."""
    t0 = time.perf_counter()
    input_dir = Path(input_dir)
    orders_path = input_dir / "orders.csv"
    items_path = input_dir / "order_items.csv"
    products_path = input_dir / "products.csv"

    for req_p in (orders_path, items_path, products_path):
        if not req_p.exists():
            raise FileNotFoundError(f"Required input CSV missing: {req_p}")

    orders_df = pd.read_csv(orders_path)
    items_df = pd.read_csv(items_path)
    products_df = pd.read_csv(products_path)

    req_order_cols = {"order_id", "customer_id", "transaction_status"}
    req_item_cols = {"order_id", "product_id", "quantity"}
    req_prod_cols = {"product_id", "product_name"}
    if not req_order_cols.issubset(orders_df.columns):
        raise ValueError(f"orders.csv missing required columns: {sorted(req_order_cols - set(orders_df.columns))}")
    if not req_item_cols.issubset(items_df.columns):
        raise ValueError(f"order_items.csv missing required columns: {sorted(req_item_cols - set(items_df.columns))}")
    if not req_prod_cols.issubset(products_df.columns):
        raise ValueError(f"products.csv missing required columns: {sorted(req_prod_cols - set(products_df.columns))}")

    raw_orders_cnt = len(orders_df)
    raw_items_cnt = len(items_df)
    missing_orders = {k: int(v) for k, v in orders_df.isna().sum().to_dict().items()}
    missing_items = {k: int(v) for k, v in items_df.isna().sum().to_dict().items()}

    exact_order_dups = int(orders_df.duplicated().sum())
    exact_item_dups = int(items_df.duplicated().sum())
    orders_df = orders_df.drop_duplicates().copy()
    items_df = items_df.drop_duplicates().copy()

    # Vectorized order validation
    oid_series = orders_df["order_id"].astype(str).str.strip()
    oid_missing = orders_df["order_id"].isna() | (oid_series == "") | (oid_series.str.lower() == "nan")
    dup_oid_counts = oid_series[~oid_missing].value_counts()
    conflicting_order_ids = set(dup_oid_counts[dup_oid_counts > 1].index)

    status_series = orders_df["transaction_status"].astype(str).str.strip().str.upper()
    bad_status = ~status_series.isin(ALLOWED_STATUSES)
    if "order_sequence" in orders_df.columns:
        seq_num = pd.to_numeric(orders_df["order_sequence"], errors="coerce")
        bad_seq = orders_df["order_sequence"].notna() & (seq_num.isna() | (seq_num < 1))
    else:
        bad_seq = pd.Series(False, index=orders_df.index)

    if "transaction_timestamp" in orders_df.columns:
        ts_raw = orders_df["transaction_timestamp"]
        ts_parsed = pd.to_datetime(ts_raw, errors="coerce", utc=True)
        bad_ts = ts_raw.notna() & ts_parsed.isna()
    else:
        bad_ts = pd.Series(False, index=orders_df.index)

    bad_conflict = oid_series.isin(conflicting_order_ids)
    bad_order_mask = oid_missing | bad_conflict | bad_status | bad_seq | bad_ts

    quarantined: List[Dict[str, Any]] = []
    if bad_order_mask.any():
        for idx in orders_df.index[bad_order_mask]:
            reason = (
                "MISSING_ORDER_ID" if oid_missing.loc[idx]
                else "CONFLICTING_DUPLICATE_ORDER_ID" if bad_conflict.loc[idx]
                else "UNSUPPORTED_STATUS" if bad_status.loc[idx]
                else "INVALID_ORDER_SEQUENCE" if bad_seq.loc[idx]
                else "INVALID_TIMESTAMP"
            )
            quarantined.append({
                "source_table": "orders",
                "source_record_reference": f"orders_row_{idx}",
                "order_id": oid_series.loc[idx],
                "product_id": None,
                "reason_code": reason,
            })

    clean_orders = orders_df[~bad_order_mask].copy()
    clean_orders["_oid_str"] = oid_series[~bad_order_mask].values
    valid_order_ids = set(clean_orders["_oid_str"])
    valid_prod_ids = set(products_df["product_id"].astype(str).str.strip())

    # Vectorized order-item validation
    item_oid = items_df["order_id"].astype(str).str.strip()
    item_pid = items_df["product_id"].astype(str).str.strip()
    item_oid_missing = items_df["order_id"].isna() | (item_oid == "") | (item_oid.str.lower() == "nan")
    item_pid_missing = items_df["product_id"].isna() | (item_pid == "") | (item_pid.str.lower() == "nan")
    item_orphan = (~item_oid_missing) & (~item_oid.isin(valid_order_ids))
    item_bad_prod = (~item_pid_missing) & (~item_pid.isin(valid_prod_ids))
    qty_num = pd.to_numeric(items_df["quantity"], errors="coerce")
    item_bad_qty = qty_num.isna() | (qty_num <= 0)

    if "unit_price" in items_df.columns:
        price_num = pd.to_numeric(items_df["unit_price"], errors="coerce")
        item_bad_price = items_df["unit_price"].notna() & (price_num.isna() | (price_num < 0))
    else:
        price_num = pd.Series(np.nan, index=items_df.index)
        item_bad_price = pd.Series(False, index=items_df.index)

    if "currency" in items_df.columns:
        curr_series = items_df["currency"].fillna("INR").astype(str).str.strip().str.upper()
        item_bad_curr = ~curr_series.isin(SUPPORTED_CURRENCIES)
    else:
        curr_series = pd.Series("INR", index=items_df.index)
        item_bad_curr = pd.Series(False, index=items_df.index)

    bad_item_mask = (
        item_oid_missing | item_pid_missing | item_orphan | item_bad_prod
        | item_bad_qty | item_bad_price | item_bad_curr
    )
    if bad_item_mask.any():
        for idx in items_df.index[bad_item_mask]:
            reason = (
                "MISSING_ORDER_ID" if item_oid_missing.loc[idx]
                else "MISSING_PRODUCT_ID" if item_pid_missing.loc[idx]
                else "ORPHAN_ORDER_ID" if item_orphan.loc[idx]
                else "INVALID_PRODUCT_REFERENCE" if item_bad_prod.loc[idx]
                else "NON_POSITIVE_QUANTITY" if item_bad_qty.loc[idx]
                else "NEGATIVE_PRICE" if item_bad_price.loc[idx]
                else "UNSUPPORTED_CURRENCY"
            )
            quarantined.append({
                "source_table": "order_items",
                "source_record_reference": f"order_items_row_{idx}",
                "order_id": item_oid.loc[idx],
                "product_id": item_pid.loc[idx],
                "reason_code": reason,
            })

    clean_items = items_df[~bad_item_mask].copy()
    if not clean_items.empty:
        clean_items["_oid_str"] = item_oid[~bad_item_mask].values
        clean_items["_pid_str"] = item_pid[~bad_item_mask].values
        clean_items["_qty_num"] = qty_num[~bad_item_mask].astype(float).values
        clean_items["_price_num"] = price_num[~bad_item_mask].astype(float).values
        clean_items["_cost_num"] = pd.to_numeric(clean_items["cost_price"], errors="coerce") if "cost_price" in clean_items.columns else np.nan
        clean_items["_currency"] = curr_series[~bad_item_mask].values
    else:
        clean_items = pd.DataFrame(columns=["_oid_str", "_pid_str", "_qty_num", "_price_num", "_cost_num", "_currency"])

    repeated_pairs = int(clean_items.duplicated(subset=["_oid_str", "_pid_str"]).sum()) if not clean_items.empty else 0
    if not clean_items.empty:
        agg_items = clean_items.groupby(["_oid_str", "_pid_str"], as_index=False).agg(
            quantity=("_qty_num", "sum"),
            unit_price=("_price_num", "first"),
            cost_price=("_cost_num", "first"),
            currency=("_currency", "first"),
        )
    else:
        agg_items = pd.DataFrame(columns=["_oid_str", "_pid_str", "quantity", "unit_price", "cost_price", "currency"])

    merged = agg_items.merge(clean_orders, on="_oid_str", how="inner")

    mapping_df, unmatched_products = build_product_identity_mappings(
        source_dataset=source_dataset,
        source_products_df=products_df,
        basketiq_catalogue=basketiq_catalogue,
    )
    ext_to_canon = dict(zip(mapping_df["external_product_id"].astype(str), mapping_df["canonical_product_id"]))

    if merged.empty:
        canonical = pd.DataFrame(columns=CANONICAL_COLUMNS)
    else:
        canonical = pd.DataFrame({
            "source_dataset": source_dataset,
            "source_transaction_id": merged["_oid_str"],
            "source_customer_id": merged["customer_id"].astype(str),
            "source_product_id": merged["_pid_str"],
            "canonical_transaction_id": source_dataset + ":" + merged["_oid_str"],
            "canonical_customer_id": merged["customer_id"].apply(lambda u: canonicalize_customer_id(source_dataset, u)),
            "canonical_product_id": merged["_pid_str"].map(ext_to_canon),
            "quantity": merged["quantity"],
            "unit_price": merged["unit_price"],
            "currency": merged["currency"],
            "cost_price": merged["cost_price"],
            "transaction_timestamp": merged["transaction_timestamp"] if "transaction_timestamp" in merged.columns else None,
            "order_sequence": pd.to_numeric(merged["order_sequence"], errors="coerce").astype("Int64") if "order_sequence" in merged.columns else pd.Series([pd.NA] * len(merged), dtype="Int64"),
            "day_of_week": pd.to_numeric(merged["day_of_week"], errors="coerce") if "day_of_week" in merged.columns else np.nan,
            "hour_of_day": pd.to_numeric(merged["hour_of_day"], errors="coerce") if "hour_of_day" in merged.columns else np.nan,
            "days_since_prior_order": pd.to_numeric(merged["days_since_prior_order"], errors="coerce") if "days_since_prior_order" in merged.columns else np.nan,
            "transaction_status": merged["transaction_status"].astype(str).str.upper(),
            "is_synthetic": merged["is_synthetic"].astype(bool) if "is_synthetic" in merged.columns else describe_provenance(source_dataset)["is_synthetic"],
            "source_record_reference": merged["_oid_str"] + "#" + merged["_pid_str"],
        })

    return _finalize_preprocessing_outputs(
        canonical_df=canonical,
        products_df=products_df,
        mapping_df=mapping_df,
        unmatched_products=unmatched_products,
        quarantined=quarantined,
        source_dataset=source_dataset,
        output_dir=Path(output_dir),
        source_counts={
            "source_orders": raw_orders_cnt,
            "source_customers": int(orders_df["customer_id"].dropna().nunique()),
            "source_products": int(len(products_df)),
            "source_order_items": raw_items_cnt,
            "exact_duplicate_orders_removed": exact_order_dups,
            "exact_duplicate_items_removed": exact_item_dups,
            "repeated_order_product_aggregated": repeated_pairs,
            "missing_values_orders": missing_orders,
            "missing_values_items": missing_items,
            "legacy_anomalies": {},
            "source_file_hashes": {
                "orders.csv": sha256_file(orders_path),
                "order_items.csv": sha256_file(items_path),
                "products.csv": sha256_file(products_path),
            },
        },
        elapsed_sec=time.perf_counter() - t0,
    )


def _finalize_preprocessing_outputs(
    canonical_df: pd.DataFrame,
    products_df: pd.DataFrame,
    mapping_df: pd.DataFrame,
    unmatched_products: List[Dict[str, Any]],
    quarantined: List[Dict[str, Any]],
    source_dataset: str,
    output_dir: Path,
    source_counts: Dict[str, Any],
    elapsed_sec: float,
) -> Dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    enriched_df, temporal_coverage = _add_temporal_columns(canonical_df)

    # Separate cancelled / failed / pending orders from eligible basket transactions
    # Note: UNKNOWN_UNAVAILABLE (datasets without cancellation flag, like Instacart) remains eligible
    eligible_mask = ~enriched_df["transaction_status"].isin(EXCLUDED_STATUSES) if not enriched_df.empty else pd.Series(dtype=bool)
    eligible_df = enriched_df[eligible_mask].copy() if not enriched_df.empty else enriched_df.copy()
    cancelled_or_failed_df = enriched_df[~eligible_mask].copy() if not enriched_df.empty else enriched_df.copy()

    cancelled_tx_count = int(
        cancelled_or_failed_df[cancelled_or_failed_df["transaction_status"] == "CANCELLED"]["canonical_transaction_id"].nunique()
    ) if not cancelled_or_failed_df.empty else 0
    failed_or_excluded_tx_count = int(
        cancelled_or_failed_df["canonical_transaction_id"].nunique()
    ) if not cancelled_or_failed_df.empty else 0

    baskets_df, basket_stats = build_baskets(eligible_df)
    split_manifest = build_train_test_splits(eligible_df, baskets_df)

    # Build pseudonymous customer identity table
    if not enriched_df.empty:
        cust_df = enriched_df[["canonical_customer_id", "source_dataset", "is_synthetic"]].drop_duplicates().sort_values("canonical_customer_id")
    else:
        cust_df = pd.DataFrame(columns=["canonical_customer_id", "source_dataset", "is_synthetic"])

    quarantine_df = pd.DataFrame(quarantined, columns=["source_table", "source_record_reference", "order_id", "product_id", "reason_code"])

    _atomic_write_csv(eligible_df, output_dir / "cleaned_transactions.csv")
    _atomic_write_csv(products_df, output_dir / "cleaned_products.csv")
    _atomic_write_csv(cust_df, output_dir / "customer_identities.csv")
    _atomic_write_csv(mapping_df, output_dir / "product_identity_mappings.csv")
    _atomic_write_csv(quarantine_df, output_dir / "quarantined_records.csv")
    _atomic_write_text(json.dumps(unmatched_products, indent=2), output_dir / "unmatched_products.json") if False else None
    _atomic_write_text(output_dir / "unmatched_products.json", json.dumps(unmatched_products, indent=2))
    _atomic_write_text(output_dir / "baskets.json", baskets_df.to_json(orient="records", indent=2))
    _atomic_write_text(output_dir / "split_manifest.json", json.dumps(split_manifest, indent=2))

    # Distribution summaries
    if not eligible_df.empty:
        prod_freq = eligible_df.groupby("canonical_product_id")["canonical_transaction_id"].nunique()
        cust_freq = eligible_df.groupby("canonical_customer_id")["canonical_transaction_id"].nunique()
        prod_freq_summary = {
            "unique_products": int(len(prod_freq)),
            "min_orders": int(prod_freq.min()),
            "median_orders": float(prod_freq.median()),
            "max_orders": int(prod_freq.max()),
        }
        cust_freq_summary = {
            "unique_customers": int(len(cust_freq)),
            "min_orders": int(cust_freq.min()),
            "median_orders": float(cust_freq.median()),
            "max_orders": int(cust_freq.max()),
        }
    else:
        prod_freq_summary = {"unique_products": 0, "min_orders": 0, "median_orders": 0.0, "max_orders": 0}
        cust_freq_summary = {"unique_customers": 0, "min_orders": 0, "median_orders": 0.0, "max_orders": 0}

    quality_report = {
        "source_dataset": source_dataset,
        "provenance": describe_provenance(source_dataset),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(elapsed_sec, 4),
        "source_counts": source_counts,
        "reconciliation": {
            "source_order_items": source_counts["source_order_items"],
            "exact_duplicate_items_removed": source_counts["exact_duplicate_items_removed"],
            "quarantined_records": int(len(quarantine_df)),
            "repeated_items_aggregated": source_counts["repeated_order_product_aggregated"],
            "excluded_cancelled_failed_items": int(len(cancelled_or_failed_df)),
            "clean_eligible_order_items": int(len(eligible_df)),
        },
        "clean_transaction_count": int(eligible_df["canonical_transaction_id"].nunique()) if not eligible_df.empty else 0,
        "clean_order_item_count": int(len(eligible_df)),
        "cancelled_transaction_count": cancelled_tx_count,
        "excluded_non_completed_transaction_count": failed_or_excluded_tx_count,
        "rejected_quarantined_record_count": int(len(quarantine_df)),
        "unmatched_product_count": len(unmatched_products),
        "basket_size_distribution": basket_stats,
        "product_frequency_distribution": prod_freq_summary,
        "customer_order_frequency_distribution": cust_freq_summary,
        "temporal_coverage": temporal_coverage,
        "split_summary": {
            "strategy": split_manifest["strategy"],
            "train_transactions": split_manifest["train_count"],
            "test_transactions": split_manifest["test_count"],
            "leakage_verified": split_manifest["leakage_verified"],
        },
    }

    _atomic_write_text(output_dir / "data_quality_report.json", json.dumps(quality_report, indent=2))
    _atomic_write_text(output_dir / "dataset_manifest.json", json.dumps({
        "source_dataset": source_dataset,
        "provenance": describe_provenance(source_dataset),
        "files": [
            "cleaned_transactions.csv",
            "cleaned_products.csv",
            "customer_identities.csv",
            "product_identity_mappings.csv",
            "quarantined_records.csv",
            "unmatched_products.json",
            "baskets.json",
            "split_manifest.json",
            "data_quality_report.json",
        ],
    }, indent=2))

    return quality_report
