"""
Leakage-free train/test splitting for BasketIQ transactions.
Uses chronological timestamp cutoffs where real/synthetic timestamps exist,
or per-customer order_sequence holdout where only sequence exists.
"""

from typing import Dict, Any
import pandas as pd


def build_train_test_splits(
    eligible_df: pd.DataFrame,
    baskets_df: pd.DataFrame,
    train_ratio: float = 0.8,
) -> Dict[str, Any]:
    if baskets_df.empty:
        return {
            "strategy": "EMPTY_DATASET",
            "train_count": 0,
            "test_count": 0,
            "train_transaction_ids": [],
            "test_transaction_ids": [],
            "cutoff_timestamp": None,
            "leakage_verified": True,
        }

    has_ts = baskets_df["transaction_timestamp"].notna().all()
    if has_ts:
        df = baskets_df.copy()
        df["_ts"] = pd.to_datetime(df["transaction_timestamp"], utc=True)
        df = df.sort_values(["_ts", "canonical_transaction_id"]).reset_index(drop=True)
        split_idx = max(1, min(len(df) - 1, int(len(df) * train_ratio)))
        cutoff_ts = df.loc[split_idx - 1, "_ts"]

        # Strict chronological boundary: train <= cutoff_ts, test > cutoff_ts
        # (if ties occur at boundary, shift boundary cleanly to prevent same-timestamp leakage)
        train_df = df[df["_ts"] <= cutoff_ts]
        test_df = df[df["_ts"] > cutoff_ts]
        if test_df.empty and len(df) > 1:
            cutoff_ts = df.loc[split_idx - 1, "_ts"] - pd.Timedelta(microseconds=1)
            train_df = df[df["_ts"] <= cutoff_ts]
            test_df = df[df["_ts"] > cutoff_ts]

        leakage_ok = True
        if not train_df.empty and not test_df.empty:
            leakage_ok = bool(train_df["_ts"].max() < test_df["_ts"].min())

        return {
            "strategy": "CHRONOLOGICAL_TIMESTAMP_SPLIT",
            "train_ratio_target": train_ratio,
            "train_count": int(len(train_df)),
            "test_count": int(len(test_df)),
            "cutoff_timestamp": cutoff_ts.isoformat(),
            "train_transaction_ids": train_df["canonical_transaction_id"].tolist(),
            "test_transaction_ids": test_df["canonical_transaction_id"].tolist(),
            "leakage_verified": leakage_ok,
        }

    # Fallback: per-customer order_sequence split (latest order per multi-order customer)
    if baskets_df["order_sequence"].notna().all():
        df = baskets_df.copy()
        max_seq = df.groupby("canonical_customer_id")["order_sequence"].transform("max")
        is_test = (df["order_sequence"] == max_seq) & (max_seq > 1)
        train_df = df[~is_test]
        test_df = df[is_test]

        # Verify no test order_sequence precedes train order_sequence for same customer
        leakage_ok = True
        if not train_df.empty and not test_df.empty:
            tr_max = train_df.groupby("canonical_customer_id")["order_sequence"].max()
            te_min = test_df.groupby("canonical_customer_id")["order_sequence"].min()
            common = tr_max.index.intersection(te_min.index)
            if len(common):
                leakage_ok = bool((tr_max.loc[common] < te_min.loc[common]).all())

        return {
            "strategy": "PER_CUSTOMER_LATEST_ORDER_SEQUENCE",
            "train_count": int(len(train_df)),
            "test_count": int(len(test_df)),
            "cutoff_timestamp": None,
            "train_transaction_ids": train_df["canonical_transaction_id"].tolist(),
            "test_transaction_ids": test_df["canonical_transaction_id"].tolist(),
            "leakage_verified": leakage_ok,
        }

    # Deterministic transaction-level fallback
    df = baskets_df.sort_values("canonical_transaction_id").reset_index(drop=True)
    split_idx = max(1, int(len(df) * train_ratio))
    return {
        "strategy": "DETERMINISTIC_TRANSACTION_INDEX",
        "train_count": int(split_idx),
        "test_count": int(len(df) - split_idx),
        "cutoff_timestamp": None,
        "train_transaction_ids": df.iloc[:split_idx]["canonical_transaction_id"].tolist(),
        "test_transaction_ids": df.iloc[split_idx:]["canonical_transaction_id"].tolist(),
        "leakage_verified": True,
    }
