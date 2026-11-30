"""
Sparse Transaction Encoder (for FP-Growth) and Vertical TID-Set Builder (for ECLAT).
Retains single-item baskets in total transaction count N and prevents duplicate items per basket.
"""

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Tuple
import pandas as pd
from mlxtend.preprocessing import TransactionEncoder


@dataclass
class EncodedTransactions:
    total_transactions: int
    items: List[str]
    sparse_df: Optional[pd.DataFrame]
    vertical_tids: Dict[str, FrozenSet[int]]
    item_support_counts: Dict[str, int]


def encode_for_fp_growth(transactions: List[Tuple[str, ...]]) -> Tuple[Optional[pd.DataFrame], List[str]]:
    """
    Convert canonical deduplicated baskets into a sparse boolean pandas DataFrame
    in deterministic lexicographic item column order.
    """
    if not transactions:
        return None, []
    sorted_cols = sorted({item for basket in transactions for item in basket})
    if not sorted_cols:
        return None, []

    te = TransactionEncoder()
    te.columns_ = sorted_cols
    te.columns_mapping_ = {col: idx for idx, col in enumerate(sorted_cols)}
    sparse_matrix = te.transform([list(b) for b in transactions], sparse=True)
    df = pd.DataFrame.sparse.from_spmatrix(sparse_matrix, columns=sorted_cols)
    return df, sorted_cols


def build_vertical_tid_sets(transactions: List[Tuple[str, ...]]) -> Dict[str, FrozenSet[int]]:
    """
    Build vertical transaction-ID mapping: canonical_product_id -> frozenset of transaction indices (0..N-1).
    Single-item transactions remain indexed so support denominators match total transactions N.
    """
    mutable: Dict[str, set] = {}
    for tid, basket in enumerate(transactions):
        for item in basket:
            mutable.setdefault(item, set()).add(tid)
    return {item: frozenset(tids) for item, tids in sorted(mutable.items())}


def encode_transactions(transactions: List[Tuple[str, ...]]) -> EncodedTransactions:
    """Prepare both sparse horizontal encoding and vertical TID-sets deterministically."""
    vertical_tids = build_vertical_tid_sets(transactions)
    item_counts = {item: len(tids) for item, tids in vertical_tids.items()}
    sparse_df, items = encode_for_fp_growth(transactions)
    return EncodedTransactions(
        total_transactions=len(transactions),
        items=items,
        sparse_df=sparse_df,
        vertical_tids=vertical_tids,
        item_support_counts=item_counts,
    )
