"""
Reproducible Synthetic Indian Supermarket Transaction Generator (Dataset C).
All generated records carry explicit synthetic provenance (is_synthetic=True)
and must never be presented as genuine historical consumer behaviour.
"""

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd

from .provenance import ROOT_DIR, sha256_file

DEFAULT_CATALOGUE_PATH = ROOT_DIR / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

IST_TZ = timezone(timedelta(hours=5, minutes=30))

SHOPPING_CONTEXTS = {
    "breakfast": {
        "prob": 0.14,
        "hour_weights": (7, 11),
        "primary_skus": ["BIQ-161", "BIQ-162", "BIQ-054", "BIQ-051", "BIQ-166", "BIQ-167", "BIQ-170", "BIQ-171", "BIQ-070", "BIQ-177"],
        "secondary_cats": ["dairy-breakfast", "bakery-cereals", "beverages"],
    },
    "monthly_grocery": {
        "prob": 0.16,
        "hour_weights": (10, 20),
        "primary_skus": ["BIQ-001", "BIQ-005", "BIQ-011", "BIQ-012", "BIQ-018", "BIQ-020", "BIQ-091", "BIQ-095", "BIQ-126", "BIQ-127"],
        "secondary_cats": ["staples-essentials", "cooking-oils-spices", "household-essentials"],
    },
    "tea_time": {
        "prob": 0.12,
        "hour_weights": (15, 19),
        "primary_skus": ["BIQ-071", "BIQ-076", "BIQ-051", "BIQ-030", "BIQ-031", "BIQ-034", "BIQ-174", "BIQ-039"],
        "secondary_cats": ["beverages", "snacks-packaged-foods", "bakery-cereals"],
    },
    "snacks": {
        "prob": 0.13,
        "hour_weights": (16, 22),
        "primary_skus": ["BIQ-026", "BIQ-027", "BIQ-084", "BIQ-085", "BIQ-035", "BIQ-042", "BIQ-047", "BIQ-045"],
        "secondary_cats": ["snacks-packaged-foods", "beverages"],
    },
    "cooking_essentials": {
        "prob": 0.14,
        "hour_weights": (9, 20),
        "primary_skus": ["BIQ-091", "BIQ-097", "BIQ-098", "BIQ-099", "BIQ-100", "BIQ-101", "BIQ-060", "BIQ-178", "BIQ-180"],
        "secondary_cats": ["cooking-oils-spices", "staples-essentials", "fresh-produce"],
    },
    "personal_care": {
        "prob": 0.08,
        "hour_weights": (10, 21),
        "primary_skus": ["BIQ-146", "BIQ-148", "BIQ-149", "BIQ-150", "BIQ-152", "BIQ-154", "BIQ-155"],
        "secondary_cats": ["personal-care", "household-essentials"],
    },
    "household_cleaning": {
        "prob": 0.08,
        "hour_weights": (10, 20),
        "primary_skus": ["BIQ-126", "BIQ-127", "BIQ-128", "BIQ-129", "BIQ-131", "BIQ-132", "BIQ-134", "BIQ-137"],
        "secondary_cats": ["household-essentials"],
    },
    "instant_food": {
        "prob": 0.08,
        "hour_weights": (12, 22),
        "primary_skus": ["BIQ-111", "BIQ-112", "BIQ-114", "BIQ-108", "BIQ-109", "BIQ-122", "BIQ-059"],
        "secondary_cats": ["instant-ready-to-cook", "cooking-oils-spices", "beverages"],
    },
    "mixed_general": {
        "prob": 0.07,
        "hour_weights": (8, 21),
        "primary_skus": [],
        "secondary_cats": [],
    },
}


def load_basketiq_catalogue(catalogue_path: Path = DEFAULT_CATALOGUE_PATH) -> List[Dict[str, Any]]:
    data = json.loads(Path(catalogue_path).read_text(encoding="utf-8"))
    return data["products"]


def generate_synthetic_dataset(
    output_dir: Path,
    num_customers: int = 1000,
    num_transactions: int = 10000,
    months: int = 12,
    seed: int = 42,
    catalogue_path: Path = DEFAULT_CATALOGUE_PATH,
) -> Dict[str, Any]:
    """
    Generate a reproducible synthetic BasketIQ transaction dataset over the verified 180-SKU catalogue.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    products = load_basketiq_catalogue(catalogue_path)
    prod_by_sku = {p["sku"]: p for p in products}
    all_skus = [p["sku"] for p in products]
    skus_by_cat: Dict[str, List[str]] = {}
    for p in products:
        skus_by_cat.setdefault(p["categorySlug"], []).append(p["sku"])

    # Assign long-tail product popularity weights (Zipf-like variation)
    pop_raw = rng.pareto(1.4, size=len(all_skus)) + 0.5
    pop_probs = pop_raw / pop_raw.sum()

    # Assign customer purchase propensity weights so order counts vary naturally across 1,000 customers
    cust_ids = [f"SYN-CUST-{i:04d}" for i in range(1, num_customers + 1)]
    cust_weights = rng.gamma(shape=1.8, scale=1.0, size=num_customers)
    cust_probs = cust_weights / cust_weights.sum()

    # Sample customer assignments for num_transactions and generate timestamps across simulated months
    assigned_cust_idx = rng.choice(num_customers, size=num_transactions, p=cust_probs)
    end_dt = datetime(2026, 10, 31, 22, 0, tzinfo=IST_TZ)
    total_days = max(30, months * 30)
    start_dt = end_dt - timedelta(days=total_days)

    context_names = list(SHOPPING_CONTEXTS.keys())
    context_probs = np.array([SHOPPING_CONTEXTS[c]["prob"] for c in context_names])
    context_probs /= context_probs.sum()

    # Pre-generate raw orders with timestamps so per-customer order_sequence is chronologically consistent
    raw_txs = []
    for tx_i in range(1, num_transactions + 1):
        c_idx = int(assigned_cust_idx[tx_i - 1])
        ctx_name = str(rng.choice(context_names, p=context_probs))
        ctx = SHOPPING_CONTEXTS[ctx_name]

        # Day offset (slightly higher weekend volume)
        day_offset = int(rng.integers(0, total_days))
        base_date = start_dt + timedelta(days=day_offset)
        # Weekend nudge with 15% probability on Sat/Sun
        if base_date.weekday() < 5 and rng.random() < 0.12:
            shift = 5 - base_date.weekday() if rng.random() < 0.5 else 6 - base_date.weekday()
            base_date = min(end_dt, base_date + timedelta(days=shift))

        h_low, h_high = ctx["hour_weights"]
        hour = int(rng.integers(h_low, h_high + 1))
        minute = int(rng.integers(0, 60))
        second = int(rng.integers(0, 60))
        ts = base_date.replace(hour=hour, minute=minute, second=second)

        # Status: ~95% COMPLETED, ~3% CANCELLED, ~2% PAYMENT_FAILED
        r_stat = rng.random()
        if r_stat < 0.95:
            status = "COMPLETED"
        elif r_stat < 0.98:
            status = "CANCELLED"
        else:
            status = "PAYMENT_FAILED"

        raw_txs.append({
            "customer_id": cust_ids[c_idx],
            "context": ctx_name,
            "ts": ts,
            "status": status,
        })

    # Sort chronologically to assign deterministic transaction IDs & per-customer sequences
    raw_txs.sort(key=lambda x: (x["ts"], x["customer_id"]))

    last_ts_by_cust: Dict[str, datetime] = {}
    seq_by_cust: Dict[str, int] = {}

    order_rows = []
    item_rows = []
    seen_customers = set()

    for idx, tx in enumerate(raw_txs, start=1):
        tx_id = f"SYN-ORD-{idx:06d}"
        cust_id = tx["customer_id"]
        seen_customers.add(cust_id)
        seq = seq_by_cust.get(cust_id, 0) + 1
        seq_by_cust[cust_id] = seq

        prev_ts = last_ts_by_cust.get(cust_id)
        days_since = round((tx["ts"] - prev_ts).total_seconds() / 86400.0, 2) if prev_ts is not None else np.nan
        last_ts_by_cust[cust_id] = tx["ts"]

        ctx = SHOPPING_CONTEXTS[tx["context"]]
        # Variable basket size (1 to 13 items depending on context, including realistic quick single-item buys)
        if tx["context"] == "monthly_grocery":
            target_size = int(rng.integers(6, 14))
        elif tx["context"] in {"snacks", "instant_food", "personal_care", "mixed_general"}:
            target_size = int(rng.integers(1, 6))
        else:
            target_size = int(rng.integers(2, 9))

        chosen_skus: List[str] = []
        # Probabilistically draw 1..4 context primary items (never deterministic!)
        prim_pool = [s for s in ctx["primary_skus"] if s in prod_by_sku]
        if prim_pool:
            n_prim = min(len(prim_pool), int(rng.integers(1, min(5, target_size + 1))))
            picked = rng.choice(prim_pool, size=n_prim, replace=False)
            chosen_skus.extend([str(s) for s in picked])

        # Draw secondary items from related categories
        sec_pool = []
        for cat_slug in ctx["secondary_cats"]:
            sec_pool.extend(skus_by_cat.get(cat_slug, []))
        sec_pool = [s for s in sec_pool if s not in chosen_skus]
        while len(chosen_skus) < target_size and (sec_pool or len(chosen_skus) < len(all_skus)):
            if sec_pool and rng.random() < 0.72:
                s = str(rng.choice(sec_pool))
                sec_pool.remove(s)
                if s not in chosen_skus:
                    chosen_skus.append(s)
            else:
                s = str(rng.choice(all_skus, p=pop_probs))
                if s not in chosen_skus:
                    chosen_skus.append(s)

        # Build item rows with realistic integer quantities (1-3, occasionally 4)
        for cart_pos, sku in enumerate(chosen_skus, start=1):
            p = prod_by_sku[sku]
            qty = int(rng.choice([1, 1, 1, 2, 2, 3], p=[0.62, 0.1, 0.1, 0.1, 0.05, 0.03]))
            item_rows.append({
                "order_id": tx_id,
                "product_id": sku,
                "sku": sku,
                "quantity": qty,
                "unit_price": float(p["price"]),
                "cost_price": float(p["costPrice"]),
                "currency": "INR",
                "add_to_cart_order": cart_pos,
            })

        # Convert Python weekday (Mon=0..Sun=6) to consistent 0=Sun..6=Sat or keep standard?
        # Use Python ISO-compatible 0=Mon..6=Sun documented explicitly in Data Dictionary!
        order_rows.append({
            "order_id": tx_id,
            "customer_id": cust_id,
            "order_sequence": seq,
            "transaction_timestamp": tx["ts"].isoformat(),
            "day_of_week": tx["ts"].weekday(),
            "hour_of_day": tx["ts"].hour,
            "days_since_prior_order": days_since,
            "transaction_status": tx["status"],
            "shopping_context": tx["context"],
            "is_synthetic": True,
        })

    orders_df = pd.DataFrame(order_rows)
    items_df = pd.DataFrame(item_rows)
    products_df = pd.DataFrame([
        {
            "product_id": p["sku"],
            "sku": p["sku"],
            "product_name": p["name"],
            "category_slug": p["categorySlug"],
            "subcategory": p["subcategory"],
            "price": p["price"],
            "cost_price": p["costPrice"],
            "unit": p["unit"],
        }
        for p in products
    ])
    customers_df = pd.DataFrame({
        "customer_id": sorted(seen_customers),
        "source_dataset": "basketiq_synthetic",
        "is_synthetic": True,
    })

    orders_path = output_dir / "orders.csv"
    items_path = output_dir / "order_items.csv"
    products_path = output_dir / "products.csv"
    customers_path = output_dir / "customers.csv"

    orders_df.to_csv(orders_path, index=False)
    items_df.to_csv(items_path, index=False)
    products_df.to_csv(products_path, index=False)
    customers_df.to_csv(customers_path, index=False)

    manifest = {
        "dataset_name": "basketiq_synthetic",
        "provenance": "Dataset C — BasketIQ Supermarket Synthetic Demonstration (NOT real consumer data)",
        "is_synthetic": True,
        "seed": seed,
        "parameters": {
            "requested_customers": num_customers,
            "actual_active_customers": int(orders_df["customer_id"].nunique()),
            "num_transactions": int(len(orders_df)),
            "num_order_items": int(len(items_df)),
            "num_products_in_catalogue": len(products),
            "num_products_purchased": int(items_df["product_id"].nunique()),
            "simulated_months": months,
            "timezone": "Asia/Kolkata",
        },
        "status_counts": orders_df["transaction_status"].value_counts().to_dict(),
        "context_probs": {k: v["prob"] for k, v in SHOPPING_CONTEXTS.items()},
        "limitations": [
            "Synthetic transactions generated from probabilistic shopping contexts and Pareto popularity priors.",
            "Must never be cited as evidence of real-world consumer behaviour or live commercial revenue lift.",
        ],
        "files": {
            "orders.csv": {"bytes": orders_path.stat().st_size, "sha256": sha256_file(orders_path)},
            "order_items.csv": {"bytes": items_path.stat().st_size, "sha256": sha256_file(items_path)},
            "products.csv": {"bytes": products_path.stat().st_size, "sha256": sha256_file(products_path)},
            "customers.csv": {"bytes": customers_path.stat().st_size, "sha256": sha256_file(customers_path)},
        },
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest
