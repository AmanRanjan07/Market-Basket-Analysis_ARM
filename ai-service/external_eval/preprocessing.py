"""Reproducible Phase 9.1 preprocessing pipeline for genuine UCI Online Retail II workbook."""

from __future__ import annotations

import csv
import hashlib
import json
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from .config import (
    DATA_PROCESSED_DIR,
    DATASET_ID,
    PROVENANCE_META_PATH,
    RAW_XLSX_PATH,
    UK_SHOPPING_PERIODS,
    is_non_merchandise_stock_code,
)
from .xlsx_reader import excel_serial_to_datetime, inspect_workbook_sheets, iter_xlsx_rows


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _uk_shopping_period(hour: int) -> str:
    for period, (lo, hi) in UK_SHOPPING_PERIODS.items():
        if lo <= hour <= hi:
            return period
    return "EVENING"


def _normalize_customer_id(raw_cid: Any) -> str:
    if raw_cid is None:
        return ""
    s = str(raw_cid).strip()
    if not s or s.lower() == "nan":
        return ""
    try:
        # Excel serial floats like '13085.0' normalize cleanly to '13085'
        return str(int(round(float(s))))
    except ValueError:
        return s


def preprocess_uci_online_retail_ii(
    xlsx_path: Path = RAW_XLSX_PATH,
    out_dir: Path = DATA_PROCESSED_DIR,
) -> Dict[str, Any]:
    """Stream official UCI XLSX workbook, classify/reconcile every record, and freeze chronological splits."""
    t0 = time.perf_counter()
    if not xlsx_path.exists():
        raise FileNotFoundError(f"UCI Online Retail II workbook missing: {xlsx_path}")

    out_dir.mkdir(parents=True, exist_ok=True)
    wb_info = inspect_workbook_sheets(xlsx_path)

    raw_line_count = 0
    per_sheet_counts: Dict[str, int] = Counter()
    cancelled_rows = 0
    cancelled_invoices_set = set()
    neg_or_zero_qty_noncancel_rows = 0
    nonpositive_price_rows = 0
    non_merchandise_rows = 0
    missing_invoice_or_stock_rows = 0
    missing_customer_raw_rows = 0
    missing_desc_raw_rows = 0
    invalid_timestamp_rows = 0
    exact_duplicates_removed = 0

    raw_desc_variants: Dict[str, Counter] = defaultdict(Counter)
    seen_exact_rows = set()
    clean_records: List[Dict[str, Any]] = []

    quarantine_sample: List[Dict[str, Any]] = []

    for sheet_name, row_idx, rec in iter_xlsx_rows(xlsx_path):
        raw_line_count += 1
        per_sheet_counts[sheet_name] += 1

        inv = str(rec.get("Invoice") or "").strip()
        sc_raw = str(rec.get("StockCode") or "").strip()
        sc_norm = sc_raw.upper()
        desc_raw = str(rec.get("Description") or "").strip()
        qty_raw = rec.get("Quantity")
        dt_raw = rec.get("InvoiceDate")
        price_raw = rec.get("Price")
        cid_norm = _normalize_customer_id(rec.get("Customer ID"))
        country = str(rec.get("Country") or "Unspecified").strip() or "Unspecified"
        date1904 = rec.get("_date1904") == "1"

        if not cid_norm:
            missing_customer_raw_rows += 1
        if not desc_raw or desc_raw == "?":
            missing_desc_raw_rows += 1

        # 1. Missing essential keys
        if not inv or not sc_norm:
            missing_invoice_or_stock_rows += 1
            if len(quarantine_sample) < 200:
                quarantine_sample.append({"sheet": sheet_name, "row": row_idx, "reason": "MISSING_INVOICE_OR_STOCK", "invoice": inv, "stock_code": sc_raw})
            continue

        # 2. Numeric & timestamp parsing
        try:
            qty_val = float(qty_raw) if qty_raw is not None else float("nan")
            price_val = float(price_raw) if price_raw is not None else float("nan")
        except (ValueError, TypeError):
            missing_invoice_or_stock_rows += 1
            continue

        if dt_raw is None or str(dt_raw).strip() == "":
            invalid_timestamp_rows += 1
            continue
        try:
            tx_dt = excel_serial_to_datetime(str(dt_raw), date1904=date1904)
        except Exception:
            try:
                tx_dt = datetime.fromisoformat(str(dt_raw).strip())
            except Exception:
                invalid_timestamp_rows += 1
                continue

        # 3. Cancelled invoices (Invoice starts with 'C')
        if inv.upper().startswith("C"):
            cancelled_rows += 1
            cancelled_invoices_set.add(inv.upper())
            continue

        # 4. Return / negative-zero quantity rows (without 'C' prefix)
        if not np.isfinite(qty_val) or qty_val <= 0:
            neg_or_zero_qty_noncancel_rows += 1
            continue

        # 5. Non-positive price (damaged, complimentary adjustment, zero-price audit line)
        if not np.isfinite(price_val) or price_val <= 0:
            nonpositive_price_rows += 1
            continue

        # 6. Administrative / fee / non-merchandise stock codes
        if is_non_merchandise_stock_code(sc_norm):
            non_merchandise_rows += 1
            continue

        # 7. Exact duplicate record removal (keeps identical sheet-overlap & double-scan lines audited)
        desc_clean = " ".join(desc_raw.split()) if desc_raw and desc_raw != "?" else ""
        dedup_key = (inv, sc_norm, desc_clean, round(qty_val, 4), tx_dt.isoformat(), round(price_val, 4), cid_norm)
        if dedup_key in seen_exact_rows:
            exact_duplicates_removed += 1
            continue
        seen_exact_rows.add(dedup_key)

        if desc_clean:
            raw_desc_variants[sc_norm][desc_clean] += 1

        clean_records.append({
            "invoice": inv,
            "stock_code": sc_norm,
            "raw_description": desc_clean,
            "quantity": qty_val,
            "unit_price_gbp": round(price_val, 4),
            "timestamp": tx_dt,
            "customer_id": cid_norm,
            "country": country,
        })

    # Canonical product descriptions (most frequent cleaned description per normalized StockCode)
    canonical_desc_map: Dict[str, str] = {}
    multi_desc_skus = 0
    for sc_norm, cnt in raw_desc_variants.items():
        if len(cnt) > 1:
            multi_desc_skus += 1
        canonical_desc_map[sc_norm] = cnt.most_common(1)[0][0]

    # Aggregate legitimate repeated lines inside the same (Invoice, StockCode) cleanly
    # while keeping exact invoice-line transaction uniqueness for basket mining
    inv_prod_agg: Dict[Tuple[str, str], Dict[str, Any]] = {}
    repeated_lines_aggregated = 0
    for row in clean_records:
        key = (row["invoice"], row["stock_code"])
        line_rev = round(row["quantity"] * row["unit_price_gbp"], 4)
        if key not in inv_prod_agg:
            desc_final = canonical_desc_map.get(row["stock_code"]) or row["raw_description"] or f"UCI SKU {row['stock_code']}"
            inv_prod_agg[key] = {
                "canonical_transaction_id": f"{DATASET_ID}:{row['invoice']}",
                "raw_invoice": row["invoice"],
                "canonical_product_id": f"{DATASET_ID}:{row['stock_code']}",
                "stock_code": row["stock_code"],
                "product_name": desc_final,
                "canonical_customer_id": f"{DATASET_ID}:{row['customer_id']}" if row["customer_id"] else "",
                "has_customer_id": bool(row["customer_id"]),
                "quantity": row["quantity"],
                "unit_price_gbp": row["unit_price_gbp"],
                "line_revenue_gbp": line_rev,
                "currency": "GBP",
                "transaction_timestamp": row["timestamp"].isoformat(),
                "day_of_week": row["timestamp"].weekday(),
                "hour_of_day": row["timestamp"].hour,
                "shopping_period": _uk_shopping_period(row["timestamp"].hour),
                "country": row["country"],
                "is_synthetic": False,
            }
        else:
            repeated_lines_aggregated += 1
            agg = inv_prod_agg[key]
            agg["quantity"] += row["quantity"]
            agg["line_revenue_gbp"] = round(agg["line_revenue_gbp"] + line_rev, 4)

    clean_df = pd.DataFrame(list(inv_prod_agg.values()))
    clean_df = clean_df.sort_values(
        ["transaction_timestamp", "canonical_transaction_id", "canonical_product_id"],
        kind="mergesort",
    ).reset_index(drop=True)

    # Order-level table for exact chronological splits
    orders_df = (
        clean_df.groupby("canonical_transaction_id", as_index=False)
        .agg(
            transaction_timestamp=("transaction_timestamp", "min"),
            has_customer_id=("has_customer_id", "max"),
            canonical_customer_id=("canonical_customer_id", "first"),
            country=("country", "first"),
            item_count=("canonical_product_id", "count"),
            invoice_revenue_gbp=("line_revenue_gbp", "sum"),
        )
        .sort_values(["transaction_timestamp", "canonical_transaction_id"], kind="mergesort")
        .reset_index(drop=True)
    )

    n_orders = len(orders_df)
    train_end = int(n_orders * 0.80)
    sub_train_end = int(train_end * 0.80)

    train_ids = orders_df.iloc[:train_end]["canonical_transaction_id"].tolist()
    sub_train_ids = orders_df.iloc[:sub_train_end]["canonical_transaction_id"].tolist()
    sub_val_ids = orders_df.iloc[sub_train_end:train_end]["canonical_transaction_id"].tolist()
    test_ids = orders_df.iloc[train_end:]["canonical_transaction_id"].tolist()

    train_set = set(train_ids)
    test_set = set(test_ids)
    assert len(train_set & test_set) == 0

    clean_csv_path = out_dir / "cleaned_transactions.csv"
    clean_df.to_csv(clean_csv_path, index=False)

    # Product catalog CSV (currency GBP, no cost price / unavailable profitability)
    prod_stats = (
        clean_df.groupby(["canonical_product_id", "stock_code", "product_name"], as_index=False)
        .agg(
            clean_invoice_count=("canonical_transaction_id", "nunique"),
            median_price_gbp=("unit_price_gbp", "median"),
            total_revenue_gbp=("line_revenue_gbp", "sum"),
        )
        .sort_values("clean_invoice_count", ascending=False)
    )
    prod_stats["currency"] = "GBP"
    prod_stats["cost_price"] = np.nan
    prod_stats["cost_price_source"] = "UNAVAILABLE"
    prod_stats.to_csv(out_dir / "product_catalogue.csv", index=False)

    # Split manifest
    train_hash = hashlib.sha256("\n".join(sorted(train_ids)).encode("utf-8")).hexdigest()
    test_hash = hashlib.sha256("\n".join(sorted(test_ids)).encode("utf-8")).hexdigest()

    split_manifest = {
        "schema_version": "9.1.0",
        "dataset_id": DATASET_ID,
        "split_strategy": "CHRONOLOGICAL_INVOICE_TIMESTAMP_80_20",
        "sub_validation_strategy": "CHRONOLOGICAL_WITHIN_TRAIN_80_20",
        "total_clean_invoices": n_orders,
        "train_transactions": len(train_ids),
        "sub_train_transactions": len(sub_train_ids),
        "sub_val_transactions": len(sub_val_ids),
        "test_transactions": len(test_ids),
        "train_max_timestamp": str(orders_df.iloc[train_end - 1]["transaction_timestamp"]),
        "test_min_timestamp": str(orders_df.iloc[train_end]["transaction_timestamp"]),
        "train_test_tx_id_overlap": 0,
        "leakage_verified": True,
        "training_split_hash": train_hash,
        "test_split_hash": test_hash,
        "train_transaction_ids": train_ids,
        "sub_train_transaction_ids": sub_train_ids,
        "sub_val_transaction_ids": sub_val_ids,
        "test_transaction_ids": test_ids,
    }
    (out_dir / "split_manifest.json").write_text(json.dumps(split_manifest), encoding="utf-8")

    # Country breakdown & basket size statistics
    country_counts = orders_df["country"].value_counts().head(15).to_dict()
    sizes = orders_df["item_count"]
    size_hist_vc = sizes.value_counts().sort_index()
    clean_missing_cust_rows = int((~clean_df["has_customer_id"]).sum())
    clean_identified_custs = int(clean_df.loc[clean_df["has_customer_id"], "canonical_customer_id"].nunique())

    dq_report = {
        "schema_version": "9.1.0",
        "dataset_id": DATASET_ID,
        "provenance": {
            "dataset_group": "Dataset B — Genuine Public Benchmark (UCI Online Retail II)",
            "provenance_label": "REAL-WORLD PUBLIC DATASET",
            "is_synthetic": False,
            "has_calendar_dates": True,
            "has_cancellation_status": True,
            "has_prices_or_costs": "PRICES_GBP_ONLY_NO_WHOLESALE_COST",
            "currency": "GBP",
            "timezone_note": "Naive UK local retailer business timestamps (Europe/London context); never Asia/Kolkata.",
            "source_url": "https://archive.ics.uci.edu/dataset/502/online+retail+ii",
            "doi": "10.24432/C5CG6D",
            "license": "CC BY 4.0",
        },
        "workbook_sheets": [s[0] for s in wb_info["sheets"]],
        "raw_counts": {
            "raw_transaction_lines": raw_line_count,
            "per_sheet_lines": dict(per_sheet_counts),
            "raw_workbook_sha256": _sha256_file(xlsx_path),
            "missing_customer_id_raw_rows": missing_customer_raw_rows,
            "missing_description_raw_rows": missing_desc_raw_rows,
        },
        "reconciliation": {
            "raw_transaction_lines": raw_line_count,
            "excluded_cancelled_rows": cancelled_rows,
            "excluded_cancelled_invoices": len(cancelled_invoices_set),
            "excluded_nonpositive_qty_noncancel_rows": neg_or_zero_qty_noncancel_rows,
            "excluded_nonpositive_price_rows": nonpositive_price_rows,
            "excluded_non_merchandise_rows": non_merchandise_rows,
            "excluded_missing_keys_or_bad_numeric_rows": missing_invoice_or_stock_rows,
            "excluded_invalid_timestamp_rows": invalid_timestamp_rows,
            "exact_duplicate_lines_removed": exact_duplicates_removed,
            "valid_nonduplicate_lines_retained": len(clean_records),
            "repeated_invoice_sku_lines_aggregated": repeated_lines_aggregated,
            "final_unique_invoice_sku_lines": int(len(clean_df)),
        },
        "clean_counts": {
            "clean_transaction_count": n_orders,
            "clean_order_item_count": int(len(clean_df)),
            "unique_products": int(clean_df["canonical_product_id"].nunique()),
            "skus_with_multiple_raw_descriptions": multi_desc_skus,
            "identified_customers": clean_identified_custs,
            "invoices_with_identified_customer": int(orders_df["has_customer_id"].sum()),
            "invoices_missing_customer_id": int((~orders_df["has_customer_id"]).sum()),
            "clean_lines_missing_customer_id": clean_missing_cust_rows,
        },
        "basket_size_distribution": {
            "total_baskets": n_orders,
            "single_item_baskets": int((sizes == 1).sum()),
            "multi_item_baskets": int((sizes >= 2).sum()),
            "min_size": int(sizes.min()),
            "median_size": float(sizes.median()),
            "mean_size": round(float(sizes.mean()), 4),
            "p95_size": float(sizes.quantile(0.95)),
            "max_size": int(sizes.max()),
            "histogram_truncated_at_30": [
                {"basketSize": int(k), "count": int(v)}
                for k, v in size_hist_vc.items()
                if int(k) <= 30
            ]
            + (
                [{"basketSize": "31+", "count": int(size_hist_vc[size_hist_vc.index > 30].sum())}]
                if (size_hist_vc.index > 30).any()
                else []
            ),
        },
        "temporal_coverage": {
            "min_timestamp": str(orders_df["transaction_timestamp"].min()),
            "max_timestamp": str(orders_df["transaction_timestamp"].max()),
        },
        "top_countries_by_clean_invoices": country_counts,
        "split_summary": {
            "split_strategy": split_manifest["split_strategy"],
            "train_transactions": len(train_ids),
            "sub_train_transactions": len(sub_train_ids),
            "sub_val_transactions": len(sub_val_ids),
            "test_transactions": len(test_ids),
            "training_split_hash": train_hash,
            "leakage_verified": True,
        },
        "duration_seconds": round(time.perf_counter() - t0, 3),
    }
    (out_dir / "data_quality_report.json").write_text(json.dumps(dq_report, indent=2), encoding="utf-8")
    (out_dir / "dataset_manifest.json").write_text(
        json.dumps(
            {
                "dataset_id": DATASET_ID,
                "identity_policy": "strict_dataset_namespace_isolation (uci_online_retail_ii:* never merged with basketiq:* or legacy)",
                "currency": "GBP",
                "cost_provenance": "UNAVAILABLE",
                "training_split_hash": train_hash,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    if quarantine_sample:
        with (out_dir / "quarantine_sample.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=["sheet", "row", "reason", "invoice", "stock_code"])
            w.writeheader()
            w.writerows(quarantine_sample)

    return dq_report


if __name__ == "__main__":
    report = preprocess_uci_online_retail_ii()
    print(json.dumps({
        "raw_counts": report["raw_counts"],
        "reconciliation": report["reconciliation"],
        "clean_counts": report["clean_counts"],
        "basket_size_distribution": {k: v for k, v in report["basket_size_distribution"].items() if k != "histogram_truncated_at_30"},
        "temporal_coverage": report["temporal_coverage"],
        "split_summary": report["split_summary"],
        "duration_seconds": report["duration_seconds"],
    }, indent=2))
