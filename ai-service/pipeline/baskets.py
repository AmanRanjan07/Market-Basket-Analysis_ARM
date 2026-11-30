"""
Validated basket representation builder for Phase 4 FP-Growth and ECLAT mining.
Vectorized for fast execution over 10,000+ transactions on a standard laptop.
"""

from typing import Dict, Any, Tuple
import pandas as pd


def build_baskets(eligible_df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    if eligible_df.empty:
        empty = pd.DataFrame(columns=[
            "canonical_transaction_id",
            "canonical_customer_id",
            "source_dataset",
            "items",
            "quantities",
            "basket_size",
            "is_single_item",
            "transaction_timestamp",
            "order_sequence",
            "day_of_week",
            "hour_of_day",
        ])
        return empty, {
            "total_baskets": 0,
            "single_item_baskets": 0,
            "multi_item_baskets": 0,
            "min_size": 0,
            "median_size": 0.0,
            "mean_size": 0.0,
            "max_size": 0,
        }

    ordered = eligible_df.sort_values(["canonical_transaction_id", "canonical_product_id"])
    # Pre-aggregate per (tx, product)
    dedup = ordered.groupby(["canonical_transaction_id", "canonical_product_id"], as_index=False)["quantity"].sum()

    tx_meta = ordered.drop_duplicates("canonical_transaction_id").set_index("canonical_transaction_id")
    items_by_tx: Dict[str, list] = {}
    qty_by_tx: Dict[str, dict] = {}

    for tx_id, pid, qty in zip(dedup["canonical_transaction_id"], dedup["canonical_product_id"], dedup["quantity"]):
        pid_s = str(pid)
        items_by_tx.setdefault(tx_id, []).append(pid_s)
        qty_by_tx.setdefault(tx_id, {})[pid_s] = float(qty)

    records = []
    for tx_id in items_by_tx:
        items = items_by_tx[tx_id]
        meta = tx_meta.loc[tx_id]
        b_size = len(items)
        seq_val = meta.get("order_sequence")
        dow_val = meta.get("day_of_week")
        hr_val = meta.get("hour_of_day")
        records.append({
            "canonical_transaction_id": tx_id,
            "canonical_customer_id": meta["canonical_customer_id"],
            "source_dataset": meta["source_dataset"],
            "items": items,
            "quantities": qty_by_tx[tx_id],
            "basket_size": b_size,
            "is_single_item": b_size == 1,
            "transaction_timestamp": meta.get("transaction_timestamp"),
            "order_sequence": int(seq_val) if pd.notna(seq_val) else None,
            "day_of_week": int(dow_val) if pd.notna(dow_val) else None,
            "hour_of_day": int(hr_val) if pd.notna(hr_val) else None,
        })

    baskets_df = pd.DataFrame(records)
    sizes = baskets_df["basket_size"] if not baskets_df.empty else pd.Series(dtype=int)
    stats = {
        "total_baskets": int(len(baskets_df)),
        "single_item_baskets": int((sizes == 1).sum()) if len(sizes) else 0,
        "multi_item_baskets": int((sizes >= 2).sum()) if len(sizes) else 0,
        "min_size": int(sizes.min()) if len(sizes) else 0,
        "median_size": float(sizes.median()) if len(sizes) else 0.0,
        "mean_size": round(float(sizes.mean()), 4) if len(sizes) else 0.0,
        "max_size": int(sizes.max()) if len(sizes) else 0,
    }
    return baskets_df, stats
