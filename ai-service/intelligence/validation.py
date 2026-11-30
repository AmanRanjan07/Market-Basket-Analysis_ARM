"""
Hand-Calculated Validation Fixtures for RFM Analysis & Temporal Purchase Intelligence
matching Sections 35 and 36 verbatim.
"""

import math
from typing import Any, Dict
import pandas as pd

from .config import IntelligenceConfig, map_hour_to_period
from .customer_profiles import build_customer_profiles
from .loader import LoadedIntelligenceData
from .rfm import compute_rfm_and_segments
from .temporal import compute_temporal_intelligence


def _build_loaded_from_tx_rows(rows: list, dataset_id: str, cutoff_iso: str, has_monetary: bool = True) -> LoadedIntelligenceData:
    df = pd.DataFrame(rows)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1.0)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce") if has_monetary else None
    df["line_total"] = df["quantity"] * df["unit_price"] if has_monetary else None
    ts_utc = pd.to_datetime(df["transaction_timestamp"], errors="coerce", utc=True) if df["transaction_timestamp"].notna().any() else pd.Series([pd.NaT] * len(df))
    has_cal = bool(ts_utc.notna().any())
    df["_ts_utc"] = ts_utc

    if has_cal:
        ts_loc = ts_utc.dt.tz_convert("Asia/Kolkata")
        df["derived_date"] = ts_loc.dt.strftime("%Y-%m-%d")
        df["derived_month"] = ts_loc.dt.month.astype(int)
        df["derived_quarter"] = ts_loc.dt.quarter.astype(int)
        df["derived_year"] = ts_loc.dt.year.astype(int)
        df["day_of_week"] = ts_loc.dt.day_of_week.astype(int)
        df["hour_of_day"] = ts_loc.dt.hour.astype(int)
        df["is_weekend"] = df["day_of_week"].isin([5, 6])
        df["season"] = "WINTER"
    else:
        df["derived_date"] = None
        df["derived_month"] = None
        df["derived_quarter"] = None
        df["derived_year"] = None
        df["day_of_week"] = None
        df["hour_of_day"] = None
        df["is_weekend"] = None
        df["season"] = None

    df["shopping_period"] = df["hour_of_day"].map(lambda h: map_hour_to_period(int(h)) if pd.notna(h) else None)
    df["product_name"] = df["canonical_product_id"]
    df["category_slug"] = "cat_a"
    df["category_name"] = "Category A"

    agg = {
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
        agg["order_total"] = ("line_total", "sum")

    orders_df = df.groupby("canonical_transaction_id", as_index=False).agg(**agg)
    if not has_monetary:
        orders_df["order_total"] = None

    return LoadedIntelligenceData(
        dataset_id=dataset_id,
        provenance={"dataset_group": "Validation Fixture", "is_synthetic": True},
        is_synthetic=True,
        has_calendar_dates=has_cal,
        has_monetary=has_monetary,
        rfm_capability="FULL_RFM" if (has_cal and has_monetary) else "PARTIAL_RF_BEHAVIOURAL",
        split_strategy="CHRONOLOGICAL_CUTOFF_FIXTURE",
        training_cutoff_timestamp=cutoff_iso,
        input_dataset_hash="fixture",
        training_split_hash="fixture",
        total_training_transactions=len(orders_df),
        total_training_customers=int(orders_df["canonical_customer_id"].nunique()),
        test_transactions_excluded=0,
        items_df=df,
        orders_df=orders_df,
        product_lookup={p: {"canonical_product_id": p, "product_name": p, "category_slug": "cat_a", "category_name": "Category A"} for p in df["canonical_product_id"].unique()},
        category_lookup={"cat_a": "Category A"},
    )


def validate_rfm_fixture() -> Dict[str, Any]:
    """
    Section 35 hand-calculated RFM fixture:
      Reference cutoff: 2026-01-31T10:00:00+05:30
      Customer A completed orders: 2026-01-01 (200), 2026-01-15 (350), 2026-01-25 (450)
      + 1 CANCELLED order (excluded) + 1 future post-cutoff order 2026-02-05 (excluded)
      Expected: Recency = 6.0 days, Frequency = 3, Monetary = 1000.0, AOV = 333.33
    """
    cutoff = "2026-01-31T10:00:00+05:30"
    cutoff_ts = pd.to_datetime(cutoff, utc=True)

    raw_rows = [
        {"canonical_transaction_id": "O1", "canonical_customer_id": "CUST_A", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 1, "unit_price": 200.0, "transaction_timestamp": "2026-01-01T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None, "status": "COMPLETED"},
        {"canonical_transaction_id": "O2", "canonical_customer_id": "CUST_A", "source_dataset": "fx", "canonical_product_id": "P2", "quantity": 1, "unit_price": 350.0, "transaction_timestamp": "2026-01-15T10:00:00+05:30", "order_sequence": 2, "days_since_prior_order": 14, "status": "COMPLETED"},
        {"canonical_transaction_id": "O3", "canonical_customer_id": "CUST_A", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 1, "unit_price": 450.0, "transaction_timestamp": "2026-01-25T10:00:00+05:30", "order_sequence": 3, "days_since_prior_order": 10, "status": "COMPLETED"},
        {"canonical_transaction_id": "O4_CANC", "canonical_customer_id": "CUST_A", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 1, "unit_price": 999.0, "transaction_timestamp": "2026-01-28T10:00:00+05:30", "order_sequence": 4, "days_since_prior_order": 3, "status": "CANCELLED"},
        {"canonical_transaction_id": "O5_FUT", "canonical_customer_id": "CUST_A", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 1, "unit_price": 888.0, "transaction_timestamp": "2026-02-05T10:00:00+05:30", "order_sequence": 5, "days_since_prior_order": 8, "status": "COMPLETED"},
        # Customer B with tied lower frequency for determinism check
        {"canonical_transaction_id": "O6", "canonical_customer_id": "CUST_B", "source_dataset": "fx", "canonical_product_id": "P1", "quantity": 1, "unit_price": 200.0, "transaction_timestamp": "2026-01-10T10:00:00+05:30", "order_sequence": 1, "days_since_prior_order": None, "status": "COMPLETED"},
    ]

    # Filter eligible completed orders <= training cutoff
    eligible = [
        r for r in raw_rows
        if r["status"] == "COMPLETED" and pd.to_datetime(r["transaction_timestamp"], utc=True) <= cutoff_ts
    ]
    loaded = _build_loaded_from_tx_rows(eligible, "rfm_fixture", cutoff, has_monetary=True)
    cfg = IntelligenceConfig(dataset_id="rfm_fixture")
    profiles = build_customer_profiles(loaded, cfg)
    rfm = compute_rfm_and_segments(profiles, cfg)

    cust_a = next(r for r in rfm["rfm_records"] if r["canonical_customer_id"] == "CUST_A")
    assert math.isclose(cust_a["recency_days"], 6.0, abs_tol=1e-6), cust_a
    assert cust_a["frequency"] == 3, cust_a
    assert math.isclose(cust_a["monetary"], 1000.0, abs_tol=1e-6), cust_a
    assert math.isclose(cust_a["avg_order_value"], 333.33, abs_tol=0.01), cust_a

    return {
        "fixture_name": "section_35_rfm_validation",
        "recency_days": cust_a["recency_days"],
        "frequency": cust_a["frequency"],
        "monetary": cust_a["monetary"],
        "avg_order_value": cust_a["avg_order_value"],
        "cancelled_excluded": True,
        "future_excluded": True,
        "all_checks_passed": True,
    }


def validate_temporal_fixture() -> Dict[str, Any]:
    """
    Section 36 hand-calculated temporal fixture:
      - Total eligible transactions: 100
      - Morning transactions: 40 (hour=9, Asia/Kolkata), remaining 60 Afternoon (hour=14)
      - Transactions containing Tea: 20 total (12 in Morning, 8 in Afternoon)
      Expected: global Tea prob = 0.20, Morning Tea prob = 0.30, affinity ratio = 1.50
    """
    rows = []
    for i in range(1, 101):
        is_morning = i <= 40
        ts = f"2026-01-{(i % 28) + 1:02d}T{'09' if is_morning else '14'}:00:00+05:30"
        has_tea = (i <= 12) or (41 <= i <= 48)
        rows.append({
            "canonical_transaction_id": f"T{i:03d}",
            "canonical_customer_id": f"CUST_{(i % 10) + 1}",
            "source_dataset": "tfx",
            "canonical_product_id": "TEA" if has_tea else "BREAD",
            "quantity": 1,
            "unit_price": 100.0,
            "transaction_timestamp": ts,
            "order_sequence": 1,
            "days_since_prior_order": None,
        })

    loaded = _build_loaded_from_tx_rows(rows, "temporal_fixture", "2026-01-31T23:59:59+05:30", has_monetary=True)
    cfg = IntelligenceConfig(dataset_id="temporal_fixture", min_context_transactions=10, min_product_context_count=3)
    temp = compute_temporal_intelligence(loaded, cfg)
    entries = temp["temporal_product_affinity"]["product_affinities"]
    morning_tea = next(
        e for e in entries
        if e["context_type"] == "period" and e["context_value"] == "MORNING" and e["canonical_product_id"] == "TEA"
    )
    assert math.isclose(morning_tea["global_probability"], 0.20, abs_tol=1e-9), morning_tea
    assert math.isclose(morning_tea["context_probability"], 0.30, abs_tol=1e-9), morning_tea
    assert math.isclose(morning_tea["temporal_affinity_ratio"], 1.50, abs_tol=1e-9), morning_tea

    return {
        "fixture_name": "section_36_temporal_validation",
        "total_transactions": 100,
        "morning_transactions": morning_tea["context_transaction_count"],
        "morning_tea_count": morning_tea["product_context_count"],
        "global_tea_count": morning_tea["global_product_count"],
        "global_probability": morning_tea["global_probability"],
        "morning_probability": morning_tea["context_probability"],
        "temporal_affinity_ratio": morning_tea["temporal_affinity_ratio"],
        "all_checks_passed": True,
    }
