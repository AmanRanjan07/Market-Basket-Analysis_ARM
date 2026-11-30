"""
BasketIQ Phase 14.2 — Interactive Market Basket Analysis Research Lab.

Provides an isolated, reproducible Stages A-G analytical workflow for faculty evaluators
and analysts without modifying frozen Phase 9 artifacts or active operational models:
  Stage A: Dataset selection (classroom_demo, built-in datasets, or bounded CSV upload) + CSV template
  Stage B: Interactive preprocessing (missing, duplicate, cancelled, invalid, overlapping vs unique removals)
  Stage C: Exploratory Data Analysis (frequent products, basket sizes, customer & temporal & revenue availability)
  Stage D: Live FP-Growth & ECLAT execution with configurable thresholds, runtime & parity comparison
  Stage E: Customer RFM/segmentation & temporal intelligence (strictly from available source attributes)
  Stage F: Traditional vs Enhanced BVS recommendation generation reusing ai-service/enhanced_mba/
  Stage G: Reproducible exports (cleaned CSV, itemsets CSV, rules CSV, recommendations JSON, experiment manifest)
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import platform
import re
import time
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from enhanced_mba.association_strength import (
    compute_association_strength,
    fit_association_strength_params,
)
from enhanced_mba.config import BVSWeightProfile, EnhancedMBAConfig
from enhanced_mba.customer_relevance import compute_customer_relevance
from enhanced_mba.novelty import compute_novelty_score, fit_novelty_catalog
from enhanced_mba.normalization import fit_minmax_params
from enhanced_mba.profitability import compute_profitability_score
from enhanced_mba.scoring import compute_composite_bvs
from enhanced_mba.temporal_relevance import compute_temporal_relevance_score
from mining.association_rules import generate_association_rules
from mining.config import MiningConfig
from mining.eclat import mine_frequent_itemsets_eclat
from mining.encoding import encode_transactions
from mining.fp_growth import mine_frequent_itemsets_fpgrowth
from pipeline.schemas import EXCLUDED_STATUSES, TIMEZONE_POLICY

ROOT_DIR = Path(__file__).resolve().parent.parent
EXPLORATORY_ROOT = ROOT_DIR / "data" / "exploratory_runs"
PROCESSED_ROOT = ROOT_DIR / "data" / "processed"
CATALOGUE_PATH = ROOT_DIR / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB strict bound
MAX_UPLOAD_ROWS = 50_000
MAX_BUILTIN_SAMPLE_ROWS = 50_000

_SESSION_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{4,48}$")
_SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")

BUILTIN_DATASETS = {
    "classroom_demo": "Classroom Mini-Dataset (Deterministic 30-row Demo)",
    "basketiq_synthetic": "BasketIQ Synthetic Retail (Cleaned Corpus)",
    "legacy_instacart": "Legacy Instacart (Cleaned Corpus)",
    "uci_online_retail_ii": "UCI Online Retail II (Cleaned Corpus)",
}

WEIGHT_PRESETS: Dict[str, Dict[str, float]] = {
    "balanced": {
        "association_strength": 0.30,
        "customer_relevance": 0.25,
        "profitability": 0.15,
        "stability": 0.10,
        "novelty": 0.10,
        "temporal_relevance": 0.10,
    },
    "relevance_oriented": {
        "association_strength": 0.30,
        "customer_relevance": 0.40,
        "profitability": 0.05,
        "stability": 0.10,
        "novelty": 0.05,
        "temporal_relevance": 0.10,
    },
    "business_oriented": {
        "association_strength": 0.30,
        "customer_relevance": 0.20,
        "profitability": 0.25,
        "stability": 0.15,
        "novelty": 0.05,
        "temporal_relevance": 0.05,
    },
    "discovery_oriented": {
        "association_strength": 0.30,
        "customer_relevance": 0.20,
        "profitability": 0.10,
        "stability": 0.10,
        "novelty": 0.20,
        "temporal_relevance": 0.10,
    },
}


def _validate_session_id(session_id: str) -> str:
    if not isinstance(session_id, str) or not _SESSION_ID_RE.match(session_id):
        raise ValueError("Invalid session_id format")
    return session_id


def _session_dir(session_id: str) -> Path:
    safe_id = _validate_session_id(session_id)
    path = (EXPLORATORY_ROOT / safe_id).resolve()
    if EXPLORATORY_ROOT.resolve() not in path.parents:
        raise ValueError("Path traversal detected")
    return path


def _sanitize_filename(filename: str) -> str:
    base = Path(filename or "uploaded_dataset.csv").name
    cleaned = _SAFE_FILENAME_RE.sub("_", base).strip("._")
    if not cleaned:
        cleaned = "uploaded_dataset.csv"
    if not cleaned.lower().endswith(".csv"):
        cleaned = f"{cleaned}.csv"
    return cleaned[:80]


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _load_session_meta(session_id: str) -> Dict[str, Any]:
    sdir = _session_dir(session_id)
    meta_path = sdir / "session_meta.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"Research Lab session '{session_id}' not found")
    return json.loads(meta_path.read_text(encoding="utf-8"))


def _save_session_meta(session_id: str, meta: Dict[str, Any]) -> None:
    sdir = _session_dir(session_id)
    _atomic_write_json(sdir / "session_meta.json", meta)


def _load_catalogue_map() -> Dict[str, Dict[str, Any]]:
    if not CATALOGUE_PATH.exists():
        return {}
    try:
        items = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
        return {str(it["sku"]): it for it in items if "sku" in it}
    except Exception:
        return {}


def get_csv_template_bytes() -> bytes:
    """Return a clean downloadable CSV template for Stage A uploads."""
    rows = [
        ["transaction_id", "product_id", "product_name", "customer_id", "quantity", "unit_price", "cost_price", "timestamp", "status"],
        ["TX-1001", "BIQ-001", "Royal Harvest Classic Basmati Rice", "CUST-01", "1", "245.00", "178.00", "2026-10-01T09:15:00+05:30", "COMPLETED"],
        ["TX-1001", "BIQ-018", "GreenLeaf Organic Toor Dal", "CUST-01", "2", "165.00", "118.00", "2026-10-01T09:15:00+05:30", "COMPLETED"],
        ["TX-1002", "BIQ-049", "MeadowFresh Full Cream Milk", "CUST-02", "2", "68.00", "51.00", "2026-10-01T18:40:00+05:30", "COMPLETED"],
        ["TX-1002", "BIQ-063", "DailyBake Whole Wheat Bread", "CUST-02", "1", "55.00", "38.00", "2026-10-01T18:40:00+05:30", "COMPLETED"],
        ["TX-1003", "BIQ-001", "Royal Harvest Classic Basmati Rice", "CUST-03", "1", "245.00", "178.00", "2026-10-02T11:05:00+05:30", "COMPLETED"],
        ["TX-1003", "BIQ-018", "GreenLeaf Organic Toor Dal", "CUST-03", "1", "165.00", "118.00", "2026-10-02T11:05:00+05:30", "COMPLETED"],
    ]
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _build_classroom_demo_df() -> pd.DataFrame:
    """
    Deterministic 30-row classroom mini-dataset across BasketIQ staples, dairy, and home care.
    Intentionally includes:
      - 1 exact duplicate row (TX-D03, BIQ-018)
      - 1 cancelled transaction (TX-D13)
      - 1 invalid negative quantity row (TX-D14)
      - 1 row with missing customer_id (TX-D12)
    so faculty evaluators can demonstrate Stage B cleaning -> Stage D mining -> Stage F BVS live.
    """
    rows = [
        # Staples cluster: BIQ-001 + BIQ-018 + BIQ-031
        ("TX-D01", "BIQ-001", "Royal Harvest Classic Basmati Rice", "DEMO-C01", 1, 245.0, 175.0, "2026-10-01T09:15:00+05:30", "COMPLETED"),
        ("TX-D01", "BIQ-018", "GreenLeaf Organic Toor Dal", "DEMO-C01", 1, 165.0, 118.0, "2026-10-01T09:15:00+05:30", "COMPLETED"),
        ("TX-D01", "BIQ-031", "GoldenDrop Cold-Pressed Mustard Oil", "DEMO-C01", 1, 210.0, 152.0, "2026-10-01T09:15:00+05:30", "COMPLETED"),
        ("TX-D02", "BIQ-001", "Royal Harvest Classic Basmati Rice", "DEMO-C02", 2, 245.0, 175.0, "2026-10-02T19:20:00+05:30", "COMPLETED"),
        ("TX-D02", "BIQ-018", "GreenLeaf Organic Toor Dal", "DEMO-C02", 1, 165.0, 118.0, "2026-10-02T19:20:00+05:30", "COMPLETED"),
        ("TX-D03", "BIQ-001", "Royal Harvest Classic Basmati Rice", "DEMO-C01", 1, 245.0, 175.0, "2026-10-05T10:10:00+05:30", "COMPLETED"),
        ("TX-D03", "BIQ-018", "GreenLeaf Organic Toor Dal", "DEMO-C01", 1, 165.0, 118.0, "2026-10-05T10:10:00+05:30", "COMPLETED"),
        # Intentional exact duplicate row for Stage B demonstration
        ("TX-D03", "BIQ-018", "GreenLeaf Organic Toor Dal", "DEMO-C01", 1, 165.0, 118.0, "2026-10-05T10:10:00+05:30", "COMPLETED"),
        ("TX-D04", "BIQ-001", "Royal Harvest Classic Basmati Rice", "DEMO-C03", 1, 245.0, 175.0, "2026-10-06T18:05:00+05:30", "COMPLETED"),
        ("TX-D04", "BIQ-031", "GoldenDrop Cold-Pressed Mustard Oil", "DEMO-C03", 1, 210.0, 152.0, "2026-10-06T18:05:00+05:30", "COMPLETED"),
        ("TX-D05", "BIQ-001", "Royal Harvest Classic Basmati Rice", "DEMO-C04", 1, 245.0, 175.0, "2026-10-07T14:30:00+05:30", "COMPLETED"),
        ("TX-D05", "BIQ-018", "GreenLeaf Organic Toor Dal", "DEMO-C04", 2, 165.0, 118.0, "2026-10-07T14:30:00+05:30", "COMPLETED"),
        ("TX-D05", "BIQ-031", "GoldenDrop Cold-Pressed Mustard Oil", "DEMO-C04", 1, 210.0, 152.0, "2026-10-07T14:30:00+05:30", "COMPLETED"),
        # Breakfast cluster: BIQ-049 + BIQ-063 + BIQ-082
        ("TX-D06", "BIQ-049", "MeadowFresh Full Cream Milk", "DEMO-C02", 2, 68.0, 51.0, "2026-10-08T08:00:00+05:30", "COMPLETED"),
        ("TX-D06", "BIQ-063", "DailyBake Whole Wheat Bread", "DEMO-C02", 1, 55.0, 38.0, "2026-10-08T08:00:00+05:30", "COMPLETED"),
        ("TX-D07", "BIQ-049", "MeadowFresh Full Cream Milk", "DEMO-C05", 1, 68.0, 51.0, "2026-10-09T08:30:00+05:30", "COMPLETED"),
        ("TX-D07", "BIQ-063", "DailyBake Whole Wheat Bread", "DEMO-C05", 1, 55.0, 38.0, "2026-10-09T08:30:00+05:30", "COMPLETED"),
        ("TX-D07", "BIQ-082", "TeaGarden Assam Gold Tea", "DEMO-C05", 1, 195.0, 132.0, "2026-10-09T08:30:00+05:30", "COMPLETED"),
        ("TX-D08", "BIQ-049", "MeadowFresh Full Cream Milk", "DEMO-C01", 2, 68.0, 51.0, "2026-10-10T07:45:00+05:30", "COMPLETED"),
        ("TX-D08", "BIQ-063", "DailyBake Whole Wheat Bread", "DEMO-C01", 1, 55.0, 38.0, "2026-10-10T07:45:00+05:30", "COMPLETED"),
        ("TX-D09", "BIQ-049", "MeadowFresh Full Cream Milk", "DEMO-C03", 1, 68.0, 51.0, "2026-10-11T09:05:00+05:30", "COMPLETED"),
        ("TX-D09", "BIQ-082", "TeaGarden Assam Gold Tea", "DEMO-C03", 1, 195.0, 132.0, "2026-10-11T09:05:00+05:30", "COMPLETED"),
        # Home care cluster: BIQ-129 + BIQ-137
        ("TX-D10", "BIQ-129", "SparkleHome Dishwash Gel Lemon", "DEMO-C04", 1, 135.0, 86.0, "2026-10-12T17:15:00+05:30", "COMPLETED"),
        ("TX-D10", "BIQ-137", "PureClean Liquid Detergent", "DEMO-C04", 1, 285.0, 190.0, "2026-10-12T17:15:00+05:30", "COMPLETED"),
        ("TX-D11", "BIQ-129", "SparkleHome Dishwash Gel Lemon", "DEMO-C02", 1, 135.0, 86.0, "2026-10-13T18:50:00+05:30", "COMPLETED"),
        ("TX-D11", "BIQ-137", "PureClean Liquid Detergent", "DEMO-C02", 1, 285.0, 190.0, "2026-10-13T18:50:00+05:30", "COMPLETED"),
        # Guest transaction (missing customer_id)
        ("TX-D12", "BIQ-001", "Royal Harvest Classic Basmati Rice", None, 1, 245.0, 175.0, "2026-10-14T12:10:00+05:30", "COMPLETED"),
        ("TX-D12", "BIQ-018", "GreenLeaf Organic Toor Dal", None, 1, 165.0, 118.0, "2026-10-14T12:10:00+05:30", "COMPLETED"),
        # Cancelled transaction (removed in Stage B)
        ("TX-D13", "BIQ-049", "MeadowFresh Full Cream Milk", "DEMO-C05", 2, 68.0, 51.0, "2026-10-15T16:00:00+05:30", "CANCELLED"),
        # Invalid negative quantity row (removed in Stage B)
        ("TX-D14", "BIQ-063", "DailyBake Whole Wheat Bread", "DEMO-C03", -2, 55.0, 38.0, "2026-10-16T10:00:00+05:30", "COMPLETED"),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "transaction_id",
            "product_id",
            "product_name",
            "customer_id",
            "quantity",
            "unit_price",
            "cost_price",
            "timestamp",
            "status",
        ],
    )


def inspect_csv_upload(csv_bytes: bytes, filename: str) -> Dict[str, Any]:
    """Validate upload bounds and return detected columns + 5-row preview for explicit column mapping."""
    if len(csv_bytes) == 0:
        raise ValueError("Uploaded CSV file is empty")
    if len(csv_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError(f"CSV file exceeds maximum allowed size of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB")

    safe_name = _sanitize_filename(filename)
    try:
        df = pd.read_csv(io.BytesIO(csv_bytes), nrows=MAX_UPLOAD_ROWS + 1)
    except Exception as exc:
        raise ValueError(f"Unable to parse CSV: {exc}") from exc

    if len(df) == 0:
        raise ValueError("Uploaded CSV contains headers but zero data rows")
    if len(df) > MAX_UPLOAD_ROWS:
        raise ValueError(f"Uploaded CSV exceeds maximum row cap of {MAX_UPLOAD_ROWS:,} rows")

    cols = [str(c) for c in df.columns.tolist()]
    lower_map = {c.lower().strip(): c for c in cols}

    def _guess(candidates: List[str]) -> Optional[str]:
        for cand in candidates:
            if cand in lower_map:
                return lower_map[cand]
        return None

    suggested_mapping = {
        "transaction_id": _guess(["transaction_id", "order_id", "invoiceno", "invoice", "basket_id", "tx_id"]),
        "product_id": _guess(["product_id", "sku", "stockcode", "item_id", "item_code"]),
        "product_name": _guess(["product_name", "item_name", "description", "product", "item"]),
        "customer_id": _guess(["customer_id", "user_id", "member_id", "client_id"]),
        "quantity": _guess(["quantity", "qty", "units", "count"]),
        "unit_price": _guess(["unit_price", "price", "selling_price", "amount"]),
        "cost_price": _guess(["cost_price", "unit_cost", "cost"]),
        "timestamp": _guess(["timestamp", "transaction_timestamp", "invoicedate", "order_date", "date", "created_at"]),
        "status": _guess(["status", "transaction_status", "order_status"]),
    }

    preview_df = df.head(5).fillna("")
    return {
        "filename": safe_name,
        "byte_size": len(csv_bytes),
        "row_count": int(len(df)),
        "columns": cols,
        "suggested_mapping": suggested_mapping,
        "preview_rows": preview_df.to_dict(orient="records"),
    }


def _clean_and_preprocess_df(
    raw_df: pd.DataFrame,
    mapping: Dict[str, Optional[str]],
    source_name: str,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Apply Stage B preprocessing strictly from mapped columns without inventing missing dates,
    IDs, prices, or costs. Tracks both overlapping anomaly counts and uniquely removed rows.
    """
    if len(raw_df) == 0:
        raise ValueError("Dataset contains zero rows")

    tx_col = mapping.get("transaction_id")
    pid_col = mapping.get("product_id")
    pname_col = mapping.get("product_name")
    if not tx_col or tx_col not in raw_df.columns:
        raise ValueError("Explicit column mapping for 'transaction_id' is required")
    if (not pid_col or pid_col not in raw_df.columns) and (not pname_col or pname_col not in raw_df.columns):
        raise ValueError("Explicit column mapping for 'product_id' or 'product_name' is required")

    cust_col = mapping.get("customer_id") if mapping.get("customer_id") in raw_df.columns else None
    qty_col = mapping.get("quantity") if mapping.get("quantity") in raw_df.columns else None
    price_col = mapping.get("unit_price") if mapping.get("unit_price") in raw_df.columns else None
    cost_col = mapping.get("cost_price") if mapping.get("cost_price") in raw_df.columns else None
    ts_col = mapping.get("timestamp") if mapping.get("timestamp") in raw_df.columns else None
    status_col = mapping.get("status") if mapping.get("status") in raw_df.columns else None

    missing_by_column = {str(c): int(raw_df[c].isna().sum()) for c in raw_df.columns}

    work = pd.DataFrame(index=raw_df.index)
    work["transaction_id"] = raw_df[tx_col].astype(str).where(raw_df[tx_col].notna(), None)
    work["transaction_id"] = work["transaction_id"].apply(lambda x: x.strip() if isinstance(x, str) and x.strip() else None)

    if pid_col and pid_col in raw_df.columns:
        work["product_id"] = raw_df[pid_col].astype(str).where(raw_df[pid_col].notna(), None)
        work["product_id"] = work["product_id"].apply(lambda x: x.strip() if isinstance(x, str) and x.strip() else None)
    else:
        work["product_id"] = raw_df[pname_col].astype(str).where(raw_df[pname_col].notna(), None)
        work["product_id"] = work["product_id"].apply(lambda x: x.strip() if isinstance(x, str) and x.strip() else None)

    if pname_col and pname_col in raw_df.columns:
        work["product_name"] = raw_df[pname_col].astype(str).where(raw_df[pname_col].notna(), None)
        work["product_name"] = work["product_name"].apply(lambda x: x.strip() if isinstance(x, str) and x.strip() else None)
        work["product_name"] = work["product_name"].fillna(work["product_id"])
    else:
        work["product_name"] = work["product_id"]

    if cust_col:
        work["customer_id"] = raw_df[cust_col].astype(str).where(raw_df[cust_col].notna(), None)
        work["customer_id"] = work["customer_id"].apply(lambda x: x.strip() if isinstance(x, str) and x.strip() and x.strip().lower() != "nan" else None)
    else:
        work["customer_id"] = None

    if qty_col:
        work["quantity"] = pd.to_numeric(raw_df[qty_col], errors="coerce")
    else:
        work["quantity"] = 1.0

    if price_col:
        work["unit_price"] = pd.to_numeric(raw_df[price_col], errors="coerce")
    else:
        work["unit_price"] = np.nan

    if cost_col:
        work["cost_price"] = pd.to_numeric(raw_df[cost_col], errors="coerce")
    else:
        work["cost_price"] = np.nan

    if ts_col:
        parsed_ts = pd.to_datetime(raw_df[ts_col], errors="coerce", utc=True)
        work["timestamp_parsed"] = parsed_ts
        work["timestamp"] = parsed_ts.dt.tz_convert(TIMEZONE_POLICY).dt.strftime("%Y-%m-%dT%H:%M:%S%z")
        work.loc[parsed_ts.isna(), "timestamp"] = None
    else:
        work["timestamp_parsed"] = pd.NaT
        work["timestamp"] = None

    if status_col:
        work["status"] = raw_df[status_col].astype(str).where(raw_df[status_col].notna(), "COMPLETED")
        work["status"] = work["status"].apply(lambda x: x.strip().upper() if isinstance(x, str) and x.strip() else "COMPLETED")
    else:
        work["status"] = "COMPLETED"

    # Compute individual anomaly masks (overlapping allowed)
    mask_missing_id = work["transaction_id"].isna() | work["product_id"].isna()
    mask_cancelled = work["status"].isin(EXCLUDED_STATUSES) | work["transaction_id"].fillna("").str.upper().str.startswith("C")
    mask_invalid_qty = work["quantity"].isna() | (work["quantity"] <= 0)
    mask_invalid_price = (work["unit_price"].notna() & (work["unit_price"] < 0)) if price_col else pd.Series(False, index=work.index)
    mask_exact_dup = raw_df.duplicated(keep="first")

    # Also track intra-order duplicate (transaction_id, product_id) among non-missing rows
    valid_id_rows = ~mask_missing_id
    mask_order_item_dup = pd.Series(False, index=work.index)
    if valid_id_rows.any():
        dup_sub = work.loc[valid_id_rows].duplicated(subset=["transaction_id", "product_id"], keep="first")
        mask_order_item_dup.loc[dup_sub.index] = dup_sub

    mask_any_dup = mask_exact_dup | mask_order_item_dup
    mask_remove = mask_missing_id | mask_cancelled | mask_invalid_qty | mask_invalid_price | mask_any_dup

    anomaly_flags_per_row = (
        mask_missing_id.astype(int)
        + mask_cancelled.astype(int)
        + mask_invalid_qty.astype(int)
        + mask_invalid_price.astype(int)
        + mask_any_dup.astype(int)
    )
    overlap_rows = int((anomaly_flags_per_row >= 2).sum())
    uniquely_removed_rows = int(mask_remove.sum())

    cleaned = work.loc[~mask_remove].copy()

    # Add temporal derivations ONLY when valid timestamps exist
    has_timestamps = bool(cleaned["timestamp_parsed"].notna().any())
    if has_timestamps:
        local_ts = cleaned["timestamp_parsed"].dt.tz_convert(TIMEZONE_POLICY)
        cleaned["day_of_week"] = local_ts.dt.day_name()
        cleaned["month_label"] = local_ts.dt.strftime("%Y-%m")
        cleaned["hour_of_day"] = local_ts.dt.hour
        cleaned["time_period"] = cleaned["hour_of_day"].apply(
            lambda h: (
                None if pd.isna(h)
                else "MORNING" if 5 <= int(h) < 12
                else "AFTERNOON" if 12 <= int(h) < 17
                else "EVENING" if 17 <= int(h) < 21
                else "NIGHT"
            )
        )
    else:
        cleaned["day_of_week"] = None
        cleaned["month_label"] = None
        cleaned["hour_of_day"] = None
        cleaned["time_period"] = None

    cleaned = cleaned.drop(columns=["timestamp_parsed"])

    raw_tx = int(work["transaction_id"].dropna().nunique())
    cleaned_tx = int(cleaned["transaction_id"].nunique()) if len(cleaned) > 0 else 0
    raw_prods = int(work["product_id"].dropna().nunique())
    cleaned_prods = int(cleaned["product_id"].nunique()) if len(cleaned) > 0 else 0
    raw_custs = int(work["customer_id"].dropna().nunique()) if cust_col else 0
    cleaned_custs = int(cleaned["customer_id"].dropna().nunique()) if (cust_col and len(cleaned) > 0) else 0

    raw_preview = raw_df.head(15).astype(object).fillna("").to_dict(orient="records")
    cleaned_preview = cleaned.head(15).astype(object).fillna("").to_dict(orient="records")

    summary = {
        "source_name": source_name,
        "column_mapping": mapping,
        "attribute_availability": {
            "has_customer_id": bool(cust_col and cleaned["customer_id"].notna().any()),
            "has_quantity": bool(qty_col),
            "has_unit_price": bool(price_col and cleaned["unit_price"].notna().any()),
            "has_cost_price": bool(cost_col and cleaned["cost_price"].notna().any()),
            "has_timestamps": has_timestamps,
            "has_status": bool(status_col),
        },
        "missing_by_column": missing_by_column,
        "anomaly_counts": {
            "missing_required_ids": int(mask_missing_id.sum()),
            "duplicate_rows_or_order_items": int(mask_any_dup.sum()),
            "exact_duplicate_rows": int(mask_exact_dup.sum()),
            "cancelled_or_excluded_status": int(mask_cancelled.sum()),
            "invalid_quantity": int(mask_invalid_qty.sum()),
            "invalid_negative_price": int(mask_invalid_price.sum()),
        },
        "overlapping_anomaly_rows": overlap_rows,
        "uniquely_removed_rows": uniquely_removed_rows,
        "before_after": {
            "raw_rows": int(len(raw_df)),
            "cleaned_rows": int(len(cleaned)),
            "removed_rows": uniquely_removed_rows,
            "retention_pct": round((len(cleaned) / len(raw_df)) * 100.0, 2) if len(raw_df) else 0.0,
            "raw_transactions": raw_tx,
            "cleaned_transactions": cleaned_tx,
            "raw_products": raw_prods,
            "cleaned_products": cleaned_prods,
            "raw_customers": raw_custs,
            "cleaned_customers": cleaned_custs,
        },
        "cleaning_rules_applied": [
            "Removed rows with missing transaction_id or product_id.",
            "Excluded cancelled/returned/refunded/failed transactions (and 'C'-prefixed cancellation IDs).",
            "Removed rows with non-positive or non-numeric quantity.",
            "Removed rows with negative unit_price (when unit_price is mapped).",
            "Deduplicated exact duplicate rows and duplicate (transaction_id, product_id) basket entries.",
            "Preserved missing customer_id, unit_price, cost_price, and timestamp as unavailable (zero synthetic imputation).",
        ],
        "raw_preview": raw_preview,
        "cleaned_preview": cleaned_preview,
    }
    return cleaned, summary


def create_session_from_dataset(
    dataset_id: str,
    csv_bytes: Optional[bytes] = None,
    filename: Optional[str] = None,
    column_mapping: Optional[Dict[str, Optional[str]]] = None,
) -> Dict[str, Any]:
    """
    Stage A + Stage B entry point: creates an isolated session under data/exploratory_runs/<session_id>/,
    computes SHA-256 dataset fingerprint, runs preprocessing, and persists cleaned_transactions.csv.
    """
    session_id = f"rl_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
    sdir = _session_dir(session_id)
    sdir.mkdir(parents=True, exist_ok=True)

    if dataset_id == "upload_csv":
        if not csv_bytes:
            raise ValueError("CSV file bytes are required for dataset_id='upload_csv'")
        if len(csv_bytes) > MAX_UPLOAD_BYTES:
            raise ValueError(f"Uploaded CSV exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit")
        safe_name = _sanitize_filename(filename or "uploaded.csv")
        raw_df = pd.read_csv(io.BytesIO(csv_bytes), nrows=MAX_UPLOAD_ROWS + 1)
        if len(raw_df) == 0:
            raise ValueError("Uploaded CSV has zero data rows")
        if len(raw_df) > MAX_UPLOAD_ROWS:
            raise ValueError(f"Uploaded CSV exceeds {MAX_UPLOAD_ROWS:,} row limit")
        dataset_sha256 = hashlib.sha256(csv_bytes).hexdigest()
        source_label = safe_name
        mapping = column_mapping or inspect_csv_upload(csv_bytes, safe_name)["suggested_mapping"]
        (sdir / "raw_upload.csv").write_bytes(csv_bytes)
    elif dataset_id == "classroom_demo":
        raw_df = _build_classroom_demo_df()
        csv_text = raw_df.to_csv(index=False)
        dataset_sha256 = hashlib.sha256(csv_text.encode("utf-8")).hexdigest()
        source_label = "classroom_demo_30_rows.csv"
        mapping = {
            "transaction_id": "transaction_id",
            "product_id": "product_id",
            "product_name": "product_name",
            "customer_id": "customer_id",
            "quantity": "quantity",
            "unit_price": "unit_price",
            "cost_price": "cost_price",
            "timestamp": "timestamp",
            "status": "status",
        }
    elif dataset_id in {"basketiq_synthetic", "legacy_instacart", "uci_online_retail_ii"}:
        clean_path = PROCESSED_ROOT / f"{dataset_id}_clean" / "cleaned_transactions.csv"
        if not clean_path.exists():
            raise FileNotFoundError(f"Built-in cleaned dataset not found: {clean_path}")
        raw_df = pd.read_csv(clean_path, nrows=MAX_BUILTIN_SAMPLE_ROWS)
        dataset_sha256 = hashlib.sha256(clean_path.read_bytes()).hexdigest()
        source_label = f"{dataset_id} (sample up to {MAX_BUILTIN_SAMPLE_ROWS:,} rows)"
        mapping = {
            "transaction_id": "canonical_transaction_id" if "canonical_transaction_id" in raw_df.columns else "source_transaction_id",
            "product_id": "canonical_product_id" if "canonical_product_id" in raw_df.columns else "source_product_id",
            "product_name": "product_name" if "product_name" in raw_df.columns else None,
            "customer_id": "canonical_customer_id" if "canonical_customer_id" in raw_df.columns else None,
            "quantity": "quantity" if "quantity" in raw_df.columns else None,
            "unit_price": "unit_price" if "unit_price" in raw_df.columns else None,
            "cost_price": "cost_price" if "cost_price" in raw_df.columns else None,
            "timestamp": "transaction_timestamp" if "transaction_timestamp" in raw_df.columns else None,
            "status": "transaction_status" if "transaction_status" in raw_df.columns else None,
        }
        # Enrich product names from BasketIQ catalogue if product_name column absent
        if mapping["product_name"] is None:
            cat_map = _load_catalogue_map()
            pid_c = mapping["product_id"]
            if pid_c and cat_map:
                raw_df["product_name"] = raw_df[pid_c].astype(str).map(
                    lambda s: cat_map.get(s, {}).get("name", s)
                )
                mapping["product_name"] = "product_name"
    else:
        raise ValueError(f"Unsupported dataset_id '{dataset_id}'")

    cleaned_df, prep_summary = _clean_and_preprocess_df(raw_df, mapping, source_label)
    cleaned_csv_text = cleaned_df.to_csv(index=False)
    _atomic_write_text(sdir / "cleaned_transactions.csv", cleaned_csv_text)
    _atomic_write_json(sdir / "preprocessing_summary.json", prep_summary)

    meta = {
        "session_id": session_id,
        "dataset_id": dataset_id,
        "source_name": source_label,
        "dataset_sha256": dataset_sha256,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "attribute_availability": prep_summary["attribute_availability"],
        "before_after": prep_summary["before_after"],
        "last_mining_result": None,
        "last_recommendations": None,
    }
    _save_session_meta(session_id, meta)

    return {
        "session_id": session_id,
        "dataset_id": dataset_id,
        "source_name": source_label,
        "dataset_sha256": dataset_sha256,
        "preprocessing": prep_summary,
    }


def _load_cleaned_df(session_id: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    meta = _load_session_meta(session_id)
    sdir = _session_dir(session_id)
    clean_path = sdir / "cleaned_transactions.csv"
    if not clean_path.exists():
        raise FileNotFoundError("Cleaned transactions file missing for session")
    df = pd.read_csv(clean_path)
    return df, meta


def compute_session_eda(session_id: str) -> Dict[str, Any]:
    """Stage C: Compute Exploratory Data Analysis strictly from available cleaned attributes."""
    df, meta = _load_cleaned_df(session_id)
    avail = meta["attribute_availability"]

    if len(df) == 0:
        return {
            "session_id": session_id,
            "available": False,
            "message": "Zero valid transactions remain after preprocessing.",
        }

    n_tx = int(df["transaction_id"].nunique())
    prod_groups = (
        df.groupby(["product_id", "product_name"], dropna=False)
        .agg(
            transaction_count=("transaction_id", "nunique"),
            total_quantity=("quantity", "sum"),
        )
        .reset_index()
        .sort_values(["transaction_count", "total_quantity", "product_id"], ascending=[False, False, True])
    )
    top_products = [
        {
            "product_id": str(r["product_id"]),
            "product_name": str(r["product_name"]),
            "transaction_count": int(r["transaction_count"]),
            "support_pct": round((int(r["transaction_count"]) / n_tx) * 100.0, 2) if n_tx else 0.0,
            "total_quantity": round(float(r["total_quantity"]), 2),
        }
        for _, r in prod_groups.head(15).iterrows()
    ]

    basket_sizes = df.groupby("transaction_id")["product_id"].nunique()
    size_counts = basket_sizes.value_counts().sort_index()
    basket_size_distribution = [
        {"basket_size": int(sz), "transaction_count": int(cnt)}
        for sz, cnt in size_counts.items()
    ]

    # Customer summary
    if avail.get("has_customer_id") and df["customer_id"].notna().any():
        cust_orders = df.dropna(subset=["customer_id"]).groupby("customer_id")["transaction_id"].nunique()
        repeat_cnt = int((cust_orders >= 2).sum())
        customer_eda = {
            "available": True,
            "unique_customers": int(len(cust_orders)),
            "avg_orders_per_customer": round(float(cust_orders.mean()), 2),
            "repeat_customers": repeat_cnt,
            "repeat_customer_pct": round((repeat_cnt / len(cust_orders)) * 100.0, 2) if len(cust_orders) else 0.0,
        }
    else:
        customer_eda = {
            "available": False,
            "reason": "NO_CUSTOMER_ID_MAPPED",
            "message": "Customer behavior unavailable because no customer_id column was present/valid.",
        }

    # Temporal summary
    if avail.get("has_timestamps") and df["day_of_week"].notna().any():
        tx_time = df.dropna(subset=["day_of_week"]).drop_duplicates(subset=["transaction_id"])
        dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        dow_counts = tx_time["day_of_week"].value_counts().to_dict()
        by_day = [{"day": d, "transactions": int(dow_counts.get(d, 0))} for d in dow_order]

        period_order = ["MORNING", "AFTERNOON", "EVENING", "NIGHT"]
        per_counts = tx_time["time_period"].value_counts().to_dict()
        by_period = [{"period": p, "transactions": int(per_counts.get(p, 0))} for p in period_order]

        month_counts = tx_time["month_label"].value_counts().sort_index().to_dict()
        by_month = [{"month": str(m), "transactions": int(c)} for m, c in month_counts.items()]
        temporal_eda = {
            "available": True,
            "by_day_of_week": by_day,
            "by_period": by_period,
            "by_month": by_month,
        }
    else:
        temporal_eda = {
            "available": False,
            "reason": "NO_VALID_TIMESTAMP_MAPPED",
            "message": "Time-of-day and calendar patterns unavailable because no valid timestamp column was mapped.",
        }

    # Revenue & Margin summary
    if avail.get("has_unit_price") and df["unit_price"].notna().any():
        line_rev = df["quantity"].fillna(1.0) * df["unit_price"].fillna(0.0)
        total_rev = float(line_rev.sum())
        rev_eda: Dict[str, Any] = {
            "available": True,
            "total_revenue": round(total_rev, 2),
            "avg_order_value": round(total_rev / n_tx, 2) if n_tx else 0.0,
            "margin_available": False,
        }
        if avail.get("has_cost_price") and df["cost_price"].notna().any():
            valid_cost = df["unit_price"].notna() & df["cost_price"].notna()
            margin_series = (df.loc[valid_cost, "unit_price"] - df.loc[valid_cost, "cost_price"]) * df.loc[valid_cost, "quantity"].fillna(1.0)
            rev_valid = (df.loc[valid_cost, "unit_price"] * df.loc[valid_cost, "quantity"].fillna(1.0)).sum()
            total_margin = float(margin_series.sum())
            rev_eda["margin_available"] = True
            rev_eda["total_gross_margin"] = round(total_margin, 2)
            rev_eda["gross_margin_pct"] = round((total_margin / float(rev_valid)) * 100.0, 2) if rev_valid > 0 else 0.0
    else:
        rev_eda = {
            "available": False,
            "reason": "NO_UNIT_PRICE_MAPPED",
            "message": "Revenue & profitability unavailable because unit_price was not mapped in source CSV.",
        }

    return {
        "session_id": session_id,
        "available": True,
        "summary": {
            "total_transactions": n_tx,
            "total_line_items": int(len(df)),
            "unique_products": int(df["product_id"].nunique()),
            "avg_basket_size": round(float(basket_sizes.mean()), 2),
            "median_basket_size": round(float(basket_sizes.median()), 2),
            "max_basket_size": int(basket_sizes.max()),
        },
        "top_products": top_products,
        "basket_size_distribution": basket_size_distribution,
        "customer_behavior": customer_eda,
        "temporal_patterns": temporal_eda,
        "revenue_profitability": rev_eda,
    }


def run_session_mining(
    session_id: str,
    algorithm: str = "both",
    min_support: float = 0.15,
    min_confidence: float = 0.40,
    min_lift: float = 1.0,
    max_itemset_size: int = 3,
    max_antecedent_size: int = 2,
) -> Dict[str, Any]:
    """
    Stage D: Run genuine FP-Growth and/or ECLAT + directional association rule generation
    on the session's cleaned transactions with real measured wall-clock runtime and parity check.
    """
    df, meta = _load_cleaned_df(session_id)
    if len(df) == 0:
        return {
            "session_id": session_id,
            "available": False,
            "message": "Cannot mine rules on an empty cleaned dataset.",
            "itemsets": [],
            "rules": [],
        }

    algo_clean = algorithm.strip().lower()
    if algo_clean not in {"fp_growth", "eclat", "both"}:
        raise ValueError("algorithm must be 'fp_growth', 'eclat', or 'both'")

    baskets_series = df.groupby("transaction_id")["product_id"].apply(lambda s: tuple(sorted(set(str(x) for x in s))))
    transactions = [b for b in baskets_series.tolist() if len(b) > 0]
    n_tx = len(transactions)

    if n_tx == 0:
        return {
            "session_id": session_id,
            "available": False,
            "message": "Zero non-empty baskets available for mining.",
            "itemsets": [],
            "rules": [],
        }

    prod_meta: Dict[str, Dict[str, Any]] = {}
    for _, row in df[["product_id", "product_name"]].drop_duplicates(subset=["product_id"]).iterrows():
        pid = str(row["product_id"])
        prod_meta[pid] = {"product_name": str(row["product_name"]), "name": str(row["product_name"]), "category_slug": "exploratory"}

    # Merge BasketIQ catalogue metadata where product_id matches a known SKU
    cat_map = _load_catalogue_map()
    for pid in list(prod_meta.keys()):
        if pid in cat_map:
            prod_meta[pid]["category_slug"] = cat_map[pid].get("category", "exploratory")

    encoded = encode_transactions(transactions)
    prov = {"is_synthetic": meta["dataset_id"] in {"basketiq_synthetic", "classroom_demo"}}

    results_by_algo: Dict[str, Dict[str, Any]] = {}
    algos_to_run = ["fp_growth", "eclat"] if algo_clean == "both" else [algo_clean]

    for alg in algos_to_run:
        cfg = MiningConfig(
            algorithm=alg,
            min_support=float(min_support),
            min_confidence=float(min_confidence),
            min_lift=float(min_lift),
            max_itemset_length=int(max_itemset_size),
            max_antecedent_length=int(max_antecedent_size),
            max_consequent_length=1,
            dataset_id=meta["dataset_id"],
        )
        t0 = time.perf_counter()
        if alg == "fp_growth":
            itemsets, supp_counts, diag = mine_frequent_itemsets_fpgrowth(transactions, cfg, encoded=encoded)
        else:
            itemsets, supp_counts, diag = mine_frequent_itemsets_eclat(transactions, cfg, encoded=encoded)
        rules, rule_diag = generate_association_rules(
            supp_counts, n_tx, cfg, product_metadata=prod_meta, provenance=prov
        )
        runtime_ms = round((time.perf_counter() - t0) * 1000.0, 3)

        # Attach product names to itemsets for UI clarity
        enriched_itemsets = []
        for it in itemsets:
            items_list = list(it["items"])
            enriched_itemsets.append({
                "items": items_list,
                "item_names": [prod_meta.get(x, {}).get("name", x) for x in items_list],
                "length": int(it["length"]),
                "support_count": int(it["support_count"]),
                "support": round(float(it["support"]), 6),
            })

        # Enrich rules with readable labels
        enriched_rules = []
        for r in rules:
            ant = list(r["antecedent"])
            cons = list(r["consequent"])
            enriched_rules.append({
                "rule_id": r["rule_id"],
                "algorithm": alg,
                "antecedent": ant,
                "antecedent_names": [prod_meta.get(x, {}).get("name", x) for x in ant],
                "consequent": cons,
                "consequent_names": [prod_meta.get(x, {}).get("name", x) for x in cons],
                "support": round(float(r["support"]), 6),
                "confidence": round(float(r["confidence"]), 6),
                "lift": round(float(r["lift"]), 6),
                "leverage": round(float(r["leverage"]), 6),
                "conviction": r.get("conviction"),
                "support_count": int(r.get("combined_count", r.get("both_count", round(float(r["support"]) * n_tx)))),
                "antecedent_count": int(r.get("antecedent_count", 0)),
                "consequent_count": int(r.get("consequent_count", 0)),
            })

        results_by_algo[alg] = {
            "runtime_ms": runtime_ms,
            "diagnostics": {**diag, **rule_diag},
            "itemsets": enriched_itemsets,
            "rules": enriched_rules,
        }

    primary_alg = "fp_growth" if "fp_growth" in results_by_algo else "eclat"
    primary = results_by_algo[primary_alg]

    parity: Optional[Dict[str, Any]] = None
    if algo_clean == "both":
        fpg_res = results_by_algo["fp_growth"]
        ecl_res = results_by_algo["eclat"]
        fpg_iset_keys = {tuple(sorted(x["items"])) for x in fpg_res["itemsets"]}
        ecl_iset_keys = {tuple(sorted(x["items"])) for x in ecl_res["itemsets"]}
        fpg_rule_keys = {(tuple(r["antecedent"]), tuple(r["consequent"])) for r in fpg_res["rules"]}
        ecl_rule_keys = {(tuple(r["antecedent"]), tuple(r["consequent"])) for r in ecl_res["rules"]}
        parity = {
            "fpgrowth_itemsets": len(fpg_iset_keys),
            "eclat_itemsets": len(ecl_iset_keys),
            "itemset_exact_match": fpg_iset_keys == ecl_iset_keys,
            "fpgrowth_rules": len(fpg_rule_keys),
            "eclat_rules": len(ecl_rule_keys),
            "rule_exact_match": fpg_rule_keys == ecl_rule_keys,
            "fpgrowth_runtime_ms": fpg_res["runtime_ms"],
            "eclat_runtime_ms": ecl_res["runtime_ms"],
        }

    sdir = _session_dir(session_id)
    _atomic_write_json(sdir / "itemsets.json", primary["itemsets"])
    _atomic_write_json(sdir / "rules.json", primary["rules"])

    mining_record = {
        "algorithm": algo_clean,
        "params": {
            "min_support": float(min_support),
            "min_confidence": float(min_confidence),
            "min_lift": float(min_lift),
            "max_itemset_size": int(max_itemset_size),
            "max_antecedent_size": int(max_antecedent_size),
        },
        "total_baskets": n_tx,
        "effective_min_support_count": max(1, math.ceil(float(min_support) * n_tx)),
        "primary_algorithm": primary_alg,
        "itemset_count": len(primary["itemsets"]),
        "rule_count": len(primary["rules"]),
        "runtimes_ms": {k: v["runtime_ms"] for k, v in results_by_algo.items()},
        "parity": parity,
    }
    meta["last_mining_result"] = mining_record
    _save_session_meta(session_id, meta)

    return {
        "session_id": session_id,
        "available": True,
        **mining_record,
        "itemsets": primary["itemsets"],
        "rules": primary["rules"],
        "message": (
            "No rules satisfied the selected support/confidence/lift thresholds. Try lowering min_support or min_confidence."
            if len(primary["rules"]) == 0
            else None
        ),
    }


def compute_session_intelligence(session_id: str) -> Dict[str, Any]:
    """
    Stage E: Compute Customer RFM/Segmentation and Temporal Intelligence strictly from
    available source attributes in the active session.
    """
    df, meta = _load_cleaned_df(session_id)
    avail = meta["attribute_availability"]

    # Customer Intelligence
    if avail.get("has_customer_id") and df["customer_id"].notna().any():
        cust_df = df.dropna(subset=["customer_id"]).copy()
        has_rev = bool(avail.get("has_unit_price") and cust_df["unit_price"].notna().any())
        has_ts = bool(avail.get("has_timestamps") and cust_df["day_of_week"].notna().any())

        if has_rev:
            cust_df["line_revenue"] = cust_df["quantity"].fillna(1.0) * cust_df["unit_price"].fillna(0.0)
        else:
            cust_df["line_revenue"] = 0.0

        grouped = (
            cust_df.groupby("customer_id")
            .agg(
                order_count=("transaction_id", "nunique"),
                item_count=("product_id", "count"),
                total_spend=("line_revenue", "sum"),
            )
            .reset_index()
            .sort_values(["order_count", "total_spend", "customer_id"], ascending=[False, False, True])
        )

        # Deterministic RFM-style tiering based on frequency + spend
        profiles = []
        seg_counts: Counter = Counter()
        for _, row in grouped.iterrows():
            cid = str(row["customer_id"])
            orders = int(row["order_count"])
            if orders >= 4:
                seg = "Champions"
            elif orders >= 2:
                seg = "Loyal"
            else:
                seg = "Occasional"
            seg_counts[seg] += 1

            c_rows = cust_df[cust_df["customer_id"] == cid]
            top_items = c_rows["product_id"].value_counts().head(5).index.tolist()
            profiles.append({
                "customer_id": cid,
                "segment": seg,
                "order_count": orders,
                "item_count": int(row["item_count"]),
                "total_spend": round(float(row["total_spend"]), 2) if has_rev else None,
                "top_products": [str(x) for x in top_items],
            })

        customer_intel: Dict[str, Any] = {
            "available": True,
            "rfm_dimensions_available": {
                "recency": has_ts,
                "frequency": True,
                "monetary": has_rev,
            },
            "segment_summary": [
                {"segment": k, "customers": int(v)} for k, v in seg_counts.most_common()
            ],
            "customers": profiles[:100],
        }
    else:
        customer_intel = {
            "available": False,
            "reason": "NO_CUSTOMER_ID_MAPPED",
            "message": "Customer segmentation and RFM unavailable because customer_id is absent in this dataset.",
            "customers": [],
        }

    # Temporal Intelligence
    if avail.get("has_timestamps") and df["time_period"].notna().any():
        period_top = {}
        for period in ["MORNING", "AFTERNOON", "EVENING", "NIGHT"]:
            sub = df[df["time_period"] == period]
            tx_cnt = int(sub["transaction_id"].nunique())
            top_p = [
                {"product_id": str(pid), "count": int(cnt)}
                for pid, cnt in sub["product_id"].value_counts().head(5).items()
            ]
            period_top[period] = {"transactions": tx_cnt, "top_products": top_p}
        temporal_intel: Dict[str, Any] = {
            "available": True,
            "periods": period_top,
        }
    else:
        temporal_intel = {
            "available": False,
            "reason": "NO_VALID_TIMESTAMP_MAPPED",
            "message": "Temporal context intelligence unavailable because no valid timestamp was mapped.",
        }

    return {
        "session_id": session_id,
        "customer_intelligence": customer_intel,
        "temporal_intelligence": temporal_intel,
    }


def generate_session_recommendations(
    session_id: str,
    basket_items: List[str],
    customer_id: Optional[str] = None,
    time_period: Optional[str] = None,
    weight_profile: str = "balanced",
    custom_weights: Optional[Dict[str, float]] = None,
    top_k: int = 8,
) -> Dict[str, Any]:
    """
    Stage F: Compare Traditional (Confidence/Lift) vs Enhanced BVS recommendations
    by reusing ai-service/enhanced_mba/ component scorers directly on the session's mined rules.
    """
    df, meta = _load_cleaned_df(session_id)
    sdir = _session_dir(session_id)
    rules_path = sdir / "rules.json"
    if not rules_path.exists():
        run_session_mining(session_id)
    rules: List[Dict[str, Any]] = json.loads((sdir / "rules.json").read_text(encoding="utf-8"))

    basket_set = {str(x).strip() for x in basket_items if str(x).strip()}
    if not basket_set:
        raise ValueError("At least one basket item is required")

    # Resolve weights through BVSWeightProfile (no duplicate scoring formula)
    raw_w = custom_weights or WEIGHT_PRESETS.get(weight_profile, WEIGHT_PRESETS["balanced"])
    total_w = sum(float(v) for v in raw_w.values())
    if total_w <= 0:
        raw_w = WEIGHT_PRESETS["balanced"]
        total_w = 1.0
    norm_w = {k: float(raw_w.get(k, 0.0)) / total_w for k in WEIGHT_PRESETS["balanced"]}
    wp = BVSWeightProfile(
        name=weight_profile if not custom_weights else "custom",
        description="Research Lab exploratory BVS profile",
        association_strength=norm_w["association_strength"],
        customer_relevance=norm_w["customer_relevance"],
        profitability=norm_w["profitability"],
        stability=norm_w["stability"],
        novelty=norm_w["novelty"],
        temporal_relevance=norm_w["temporal_relevance"],
    )
    cfg = EnhancedMBAConfig()

    # Match directional rules where antecedent <= basket_set and consequent disjoint from basket_set
    matched_by_consequent: Dict[str, Dict[str, Any]] = {}
    for r in rules:
        ant = set(r["antecedent"])
        cons = list(r["consequent"])
        if len(cons) != 1:
            continue
        target = cons[0]
        if target in basket_set:
            continue
        if ant and ant.issubset(basket_set):
            existing = matched_by_consequent.get(target)
            if existing is None or (r["confidence"], r["lift"], r["support"]) > (
                existing["confidence"], existing["lift"], existing["support"]
            ):
                matched_by_consequent[target] = r

    if not matched_by_consequent:
        return {
            "session_id": session_id,
            "available": True,
            "basket_items": sorted(basket_set),
            "customer_id": customer_id,
            "time_period": time_period,
            "weight_profile": wp.name,
            "recommendations": [],
            "message": "No mined association rules matched this basket under current thresholds.",
        }

    # Build session-level auxiliary statistics for A, R, P, N, T
    assoc_params = fit_association_strength_params(rules)
    n_tx = max(1, int(df["transaction_id"].nunique()))
    prod_tx_counts = df.groupby("product_id")["transaction_id"].nunique().to_dict()
    prod_names = df.drop_duplicates("product_id").set_index("product_id")["product_name"].to_dict()
    cat_map = _load_catalogue_map()

    avail = meta["attribute_availability"]
    has_price = bool(avail.get("has_unit_price") and df["unit_price"].notna().any())
    has_cost = bool(avail.get("has_cost_price") and df["cost_price"].notna().any())

    price_by_prod = df.groupby("product_id")["unit_price"].median().to_dict() if has_price else {}
    cost_by_prod = df.groupby("product_id")["cost_price"].median().to_dict() if has_cost else {}

    # Fit profitability norm params if price & cost exist
    prof_norm = {
        "unit_profit_log_p95": fit_minmax_params([0.0, 1.0], use_log1p=True),
        "margin_ratio_minmax": fit_minmax_params([0.0, 1.0], use_log1p=False),
    }
    if has_price and has_cost:
        unit_profits = []
        margin_ratios = []
        for pid, up in price_by_prod.items():
            cp = cost_by_prod.get(pid)
            if pd.notna(up) and pd.notna(cp) and float(up) > 0:
                unit_profits.append(max(0.0, float(up) - float(cp)))
                margin_ratios.append(max(0.0, (float(up) - float(cp)) / float(up)))
        if unit_profits:
            prof_norm["unit_profit_log_p95"] = fit_minmax_params(unit_profits, use_log1p=True)
            prof_norm["margin_ratio_minmax"] = fit_minmax_params(margin_ratios, use_log1p=False)

    # Customer context lookup
    cust_profile = None
    cust_prod_counts: Dict[str, int] = {}
    if customer_id and avail.get("has_customer_id"):
        c_rows = df[df["customer_id"].astype(str) == str(customer_id)]
        c_tx = int(c_rows["transaction_id"].nunique())
        if c_tx > 0:
            cust_profile = {"total_orders": c_tx}
            cust_prod_counts = c_rows.groupby("product_id")["transaction_id"].nunique().to_dict()

    # Temporal context lookup
    ctx_key = f"period:{time_period}" if (time_period and avail.get("has_timestamps")) else None
    temporal_prod_entries: Dict[str, Dict[str, Any]] = {}
    if ctx_key:
        ctx_df = df[df["time_period"] == time_period]
        ctx_tx = int(ctx_df["transaction_id"].nunique())
        if ctx_tx > 0:
            ctx_prod_tx = ctx_df.groupby("product_id")["transaction_id"].nunique().to_dict()
            for pid in matched_by_consequent.keys():
                g_prob = prod_tx_counts.get(pid, 0) / float(n_tx)
                c_prob = ctx_prod_tx.get(pid, 0) / float(ctx_tx)
                if g_prob > 0 and ctx_prod_tx.get(pid, 0) > 0:
                    temporal_prod_entries[f"{ctx_key}::{pid}"] = {
                        "evidence_sufficient": True,
                        "temporal_affinity_ratio": c_prob / g_prob,
                    }

    # Novelty catalog via enhanced_mba.novelty.fit_novelty_catalog
    nov_items_df = df[["product_id", "transaction_id"]].rename(
        columns={"product_id": "canonical_product_id", "transaction_id": "canonical_transaction_id"}
    )
    nov_cfg = EnhancedMBAConfig(novelty_min_global_support_count=1)
    novelty_catalog = fit_novelty_catalog(nov_items_df, total_transactions=n_tx, config=nov_cfg)

    # Score every candidate
    candidates = []
    for target_pid, rule in matched_by_consequent.items():
        a_res = compute_association_strength(rule, assoc_params, cfg)

        if cust_profile:
            c_freq = cust_prod_counts.get(target_pid, 0) / float(cust_profile["total_orders"])
            r_res = compute_customer_relevance(
                canonical_product_id=target_pid,
                category_slug=cat_map.get(target_pid, {}).get("category", "exploratory"),
                canonical_customer_id=str(customer_id),
                customer_profile=cust_profile,
                rfm_record={"r_score": 4},
                prod_affinity_entry={"customer_order_frequency": c_freq} if c_freq > 0 else None,
                cat_affinity_entry=None,
                segment_penetration=0.25,
                max_segment_penetration=1.0,
                config=cfg,
            )
        else:
            r_res = {"available": False, "score": None, "history_tier": "NO_HISTORY"}

        up = price_by_prod.get(target_pid)
        cp = cost_by_prod.get(target_pid)
        if has_price and has_cost and pd.notna(up) and pd.notna(cp):
            p_res = compute_profitability_score(float(up), float(cp), "session_source", prof_norm, cfg)
        else:
            p_res = {"available": False, "score": None, "reason": "PRICE_OR_COST_UNAVAILABLE"}

        c_freq_for_nov = cust_prod_counts.get(target_pid, 0) / float(cust_profile["total_orders"]) if cust_profile else 0.0
        nov_res = compute_novelty_score(
            canonical_product_id=target_pid,
            novelty_catalog=novelty_catalog,
            customer_history_tier=r_res.get("history_tier", "NO_HISTORY"),
            prod_affinity_entry={"customer_order_frequency": c_freq_for_nov} if c_freq_for_nov > 0 else None,
            config=nov_cfg,
        )

        t_res = compute_temporal_relevance_score(
            canonical_product_id=target_pid,
            rule_id=rule["rule_id"],
            context_key=ctx_key,
            temporal_product_entries=temporal_prod_entries,
            temporal_rule_entries={},
        )

        comp_scores = {
            "association_strength": a_res["score"],
            "customer_relevance": r_res["score"],
            "profitability": p_res["score"],
            "stability": None,  # Single-window exploratory dataset: stability marked unavailable cleanly
            "novelty": nov_res["score"],
            "temporal_relevance": t_res["score"],
        }
        bvs_res = compute_composite_bvs(comp_scores, wp, require_association_strength=True)

        candidates.append({
            "product_id": target_pid,
            "product_name": str(prod_names.get(target_pid, target_pid)),
            "matched_rule_id": rule["rule_id"],
            "antecedent": rule["antecedent"],
            "antecedent_names": rule["antecedent_names"],
            "support": rule["support"],
            "confidence": rule["confidence"],
            "lift": rule["lift"],
            "bvs_100": bvs_res["bvs_100"],
            "evidence_coverage": bvs_res["evidence_coverage"],
            "effective_weights": bvs_res["effective_weights"],
            "components": {
                k: round(float(v), 4) if v is not None else None
                for k, v in comp_scores.items()
            },
            "contributions_100": {
                k: round(float(v) * 100.0, 2) if v is not None else None
                for k, v in bvs_res["contributions"].items()
            },
            "customer_history_tier": r_res.get("history_tier", "NO_HISTORY"),
        })

    # Compute Traditional rank vs Enhanced BVS rank
    trad_sorted = sorted(candidates, key=lambda c: (c["confidence"], c["lift"], c["support"]), reverse=True)
    trad_rank_map = {c["product_id"]: idx + 1 for idx, c in enumerate(trad_sorted)}

    bvs_sorted = sorted(candidates, key=lambda c: (c["bvs_100"] or 0.0, c["lift"], c["confidence"]), reverse=True)
    final_list = []
    for idx, c in enumerate(bvs_sorted[:top_k]):
        bvs_rank = idx + 1
        trad_rank = trad_rank_map[c["product_id"]]
        c["traditional_rank"] = trad_rank
        c["bvs_rank"] = bvs_rank
        c["rank_delta"] = trad_rank - bvs_rank
        c["explanation"] = (
            f"Matched {' + '.join(c['antecedent_names'])} -> {c['product_name']} "
            f"(conf {c['confidence']*100:.1f}%, lift {c['lift']:.2f}x, BVS {c['bvs_100']}/100)."
        )
        final_list.append(c)

    result = {
        "session_id": session_id,
        "available": True,
        "basket_items": sorted(basket_set),
        "customer_id": customer_id,
        "time_period": time_period if ctx_key else None,
        "weight_profile": wp.name,
        "configured_weights": wp.as_dict(),
        "recommendations": final_list,
    }
    _atomic_write_json(sdir / "recommendations.json", result)
    meta["last_recommendations"] = {
        "basket_items": sorted(basket_set),
        "customer_id": customer_id,
        "time_period": result["time_period"],
        "weight_profile": wp.name,
        "count": len(final_list),
    }
    _save_session_meta(session_id, meta)
    return result


def build_export_payload(session_id: str, export_type: str) -> Tuple[bytes, str, str]:
    """Stage G: Return (content_bytes, media_type, filename) for reproducible exports."""
    meta = _load_session_meta(session_id)
    sdir = _session_dir(session_id)

    if export_type == "cleaned_csv":
        p = sdir / "cleaned_transactions.csv"
        return p.read_bytes(), "text/csv", f"basketiq_lab_{session_id}_cleaned.csv"

    if export_type == "preprocessing_json":
        p = sdir / "preprocessing_summary.json"
        return p.read_bytes(), "application/json", f"basketiq_lab_{session_id}_preprocessing.json"

    if export_type == "itemsets_csv":
        p = sdir / "itemsets.json"
        items = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["items", "item_names", "length", "support_count", "support"])
        for it in items:
            w.writerow([" | ".join(it["items"]), " | ".join(it.get("item_names", [])), it["length"], it["support_count"], it["support"]])
        return buf.getvalue().encode("utf-8"), "text/csv", f"basketiq_lab_{session_id}_itemsets.csv"

    if export_type == "rules_csv":
        p = sdir / "rules.json"
        rules = json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["rule_id", "algorithm", "antecedent", "consequent", "support", "confidence", "lift", "leverage", "conviction", "support_count"])
        for r in rules:
            w.writerow([
                r["rule_id"], r["algorithm"], " + ".join(r["antecedent"]), " + ".join(r["consequent"]),
                r["support"], r["confidence"], r["lift"], r["leverage"], r.get("conviction", ""), r["support_count"],
            ])
        return buf.getvalue().encode("utf-8"), "text/csv", f"basketiq_lab_{session_id}_rules.csv"

    if export_type == "recommendations_json":
        p = sdir / "recommendations.json"
        content = p.read_bytes() if p.exists() else b"{}"
        return content, "application/json", f"basketiq_lab_{session_id}_recommendations.json"

    if export_type == "manifest_json":
        prep = json.loads((sdir / "preprocessing_summary.json").read_text(encoding="utf-8"))
        manifest = {
            "manifest_version": "basketiq-research-lab-1.0",
            "isolation_policy": "EXPLORATORY_ISOLATED_FROM_FROZEN_AND_OPERATIONAL",
            "session_id": session_id,
            "dataset_id": meta["dataset_id"],
            "source_name": meta["source_name"],
            "dataset_sha256": meta["dataset_sha256"],
            "created_at_utc": meta["created_at_utc"],
            "exported_at_utc": datetime.now(timezone.utc).isoformat(),
            "attribute_availability": meta["attribute_availability"],
            "before_after_counts": meta["before_after"],
            "anomaly_counts": prep.get("anomaly_counts", {}),
            "uniquely_removed_rows": prep.get("uniquely_removed_rows", 0),
            "overlapping_anomaly_rows": prep.get("overlapping_anomaly_rows", 0),
            "mining_summary": meta.get("last_mining_result"),
            "recommendation_summary": meta.get("last_recommendations"),
            "environment": {
                "python_version": platform.python_version(),
                "pandas_version": pd.__version__,
                "numpy_version": np.__version__,
            },
        }
        return json.dumps(manifest, indent=2).encode("utf-8"), "application/json", f"basketiq_lab_{session_id}_manifest.json"

    raise ValueError(f"Unsupported export_type '{export_type}'")
