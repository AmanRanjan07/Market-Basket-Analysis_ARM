"""
Genuine FP-Growth Frequent-Itemset Mining Implementation using mlxtend FP-Tree
backed by exact transaction TID-set verification for integer support counts.
"""

from typing import Dict, FrozenSet, List, Optional, Tuple
from mlxtend.frequent_patterns import fpgrowth

from .config import MiningConfig
from .encoding import EncodedTransactions, encode_transactions


def mine_frequent_itemsets_fpgrowth(
    transactions: List[Tuple[str, ...]],
    config: MiningConfig,
    encoded: Optional[EncodedTransactions] = None,
) -> Tuple[List[Dict[str, object]], Dict[FrozenSet[str], int], Dict[str, object]]:
    """
    Run genuine FP-Growth on training baskets:
      1. Compute exact singleton support counts and prune infrequent items.
      2. Construct FP-Tree and mine conditional pattern bases / trees via mlxtend.frequent_patterns.fpgrowth.
      3. Reconcile exact integer support counts from vertical TID intersections so support = count / N
         has zero floating-point drift.
    Returns (ordered_itemsets_list, support_count_lookup, diagnostics_dict).
    """
    enc = encoded or encode_transactions(transactions)
    n_tx = enc.total_transactions
    min_count = config.effective_min_count(n_tx)
    min_supp = min_count / float(n_tx) if n_tx > 0 else config.min_support

    if n_tx == 0 or enc.sparse_df is None or enc.sparse_df.empty:
        return [], {}, {
            "algorithm": "fp_growth",
            "implementation": "mlxtend.frequent_patterns.fpgrowth (FP-Tree + conditional pattern bases)",
            "total_transactions": n_tx,
            "min_support_threshold": config.min_support,
            "effective_min_count": min_count,
            "frequent_singletons": 0,
            "total_frequent_itemsets": 0,
            "truncated": False,
        }

    # Check if at least one singleton meets min_count before invoking tree build
    freq_singletons = {item: cnt for item, cnt in enc.item_support_counts.items() if cnt >= min_count}
    if not freq_singletons:
        return [], {}, {
            "algorithm": "fp_growth",
            "implementation": "mlxtend.frequent_patterns.fpgrowth (FP-Tree + conditional pattern bases)",
            "total_transactions": n_tx,
            "min_support_threshold": config.min_support,
            "effective_min_count": min_count,
            "frequent_singletons": 0,
            "total_frequent_itemsets": 0,
            "truncated": False,
        }

    # Filter sparse DataFrame cleanly to frequent columns (speeds tree construction and guards min_support edge)
    freq_cols = sorted(freq_singletons.keys())
    filtered_df = enc.sparse_df[freq_cols]

    # Use slightly lower bound to avoid float cutoff drops, then filter strictly on exact integer count >= min_count
    safe_min_support = max(1e-12, (min_count - 1e-9) / float(n_tx))
    raw_df = fpgrowth(
        filtered_df,
        min_support=safe_min_support,
        use_colnames=True,
        max_len=config.max_itemset_length,
    )

    support_counts: Dict[FrozenSet[str], int] = {}
    records: List[Dict[str, object]] = []

    if raw_df is not None and not raw_df.empty:
        for itemset_fs in raw_df["itemsets"]:
            fs = frozenset(str(x) for x in itemset_fs)
            if not fs or len(fs) > config.max_itemset_length:
                continue
            # Compute exact integer transaction intersection count
            ordered_items = sorted(fs)
            tids = enc.vertical_tids[ordered_items[0]]
            for extra_item in ordered_items[1:]:
                tids = tids & enc.vertical_tids[extra_item]
            exact_count = len(tids)
            if exact_count < min_count:
                continue

            support_counts[fs] = exact_count
            records.append({
                "items": ordered_items,
                "length": len(ordered_items),
                "support_count": exact_count,
                "support": exact_count / float(n_tx),
            })

    records.sort(key=lambda r: (r["length"], -r["support_count"], r["items"]))
    diagnostics = {
        "algorithm": "fp_growth",
        "implementation": "mlxtend.frequent_patterns.fpgrowth (FP-Tree + conditional pattern bases)",
        "total_transactions": n_tx,
        "min_support_threshold": config.min_support,
        "effective_min_support": round(min_supp, 8),
        "effective_min_count": min_count,
        "frequent_singletons": len(freq_singletons),
        "total_frequent_itemsets": len(records),
        "truncated": False,
    }
    return records, support_counts, diagnostics
