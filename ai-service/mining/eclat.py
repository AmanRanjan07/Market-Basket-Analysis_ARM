"""
Genuine Independent ECLAT (Equivalence Class Clustering and bottom-up Lattice Traversal)
Implementation using Vertical Transaction-ID (TID) Set Equivalence Class Intersections.
"""

from typing import Dict, FrozenSet, List, Optional, Tuple

from .config import MiningConfig
from .encoding import EncodedTransactions, encode_transactions


def mine_frequent_itemsets_eclat(
    transactions: List[Tuple[str, ...]],
    config: MiningConfig,
    encoded: Optional[EncodedTransactions] = None,
) -> Tuple[List[Dict[str, object]], Dict[FrozenSet[str], int], Dict[str, object]]:
    """
    Run genuine Zaki ECLAT over vertical TID-sets:
      1. Build singleton TID-sets {item: frozenset(tids)}.
      2. Remove infrequent singletons (< effective_min_count).
      3. Sort frequent singletons ascending by support count (minimizes intermediate intersections),
         breaking ties lexicographically for strict determinism.
      4. Recursively expand equivalence classes: given frequent children (item_j, TID(P U {item_j})),
         intersect TID(P U {item_j}) & TID(P U {item_k}) for k > j and prune below min_count.
    """
    enc = encoded or encode_transactions(transactions)
    n_tx = enc.total_transactions
    min_count = config.effective_min_count(n_tx)
    min_supp = min_count / float(n_tx) if n_tx > 0 else config.min_support

    if n_tx == 0 or not enc.vertical_tids:
        return [], {}, {
            "algorithm": "eclat",
            "implementation": "Vertical TID-Set Equivalence Class Traversal (ECLAT)",
            "total_transactions": n_tx,
            "min_support_threshold": config.min_support,
            "effective_min_count": min_count,
            "frequent_singletons": 0,
            "total_frequent_itemsets": 0,
            "candidates_evaluated": 0,
            "truncated": False,
        }

    freq_singletons = sorted(
        [(item, tids) for item, tids in enc.vertical_tids.items() if len(tids) >= min_count],
        key=lambda pair: (len(pair[1]), pair[0]),
    )
    if not freq_singletons:
        return [], {}, {
            "algorithm": "eclat",
            "implementation": "Vertical TID-Set Equivalence Class Traversal (ECLAT)",
            "total_transactions": n_tx,
            "min_support_threshold": config.min_support,
            "effective_min_count": min_count,
            "frequent_singletons": 0,
            "total_frequent_itemsets": 0,
            "candidates_evaluated": 0,
            "truncated": False,
        }

    support_counts: Dict[FrozenSet[str], int] = {}
    records: List[Dict[str, object]] = []
    max_len = config.max_itemset_length
    max_candidates = config.max_candidates
    candidates_evaluated = 0
    truncated = False

    def _expand(prefix: Tuple[str, ...], children: List[Tuple[str, FrozenSet[int]]]) -> None:
        nonlocal candidates_evaluated, truncated
        if truncated:
            return
        for idx, (item_j, tids_j) in enumerate(children):
            new_prefix = prefix + (item_j,)
            fs = frozenset(new_prefix)
            count = len(tids_j)
            support_counts[fs] = count
            ordered = sorted(fs)
            records.append({
                "items": ordered,
                "length": len(ordered),
                "support_count": count,
                "support": count / float(n_tx),
            })

            if len(new_prefix) < max_len and idx + 1 < len(children):
                next_children: List[Tuple[str, FrozenSet[int]]] = []
                for k in range(idx + 1, len(children)):
                    if candidates_evaluated >= max_candidates:
                        truncated = True
                        return
                    candidates_evaluated += 1
                    item_k, tids_k = children[k]
                    inter_tids = tids_j & tids_k
                    if len(inter_tids) >= min_count:
                        next_children.append((item_k, inter_tids))
                if next_children:
                    _expand(new_prefix, next_children)

    candidates_evaluated = len(freq_singletons)
    _expand((), freq_singletons)

    records.sort(key=lambda r: (r["length"], -r["support_count"], r["items"]))
    diagnostics = {
        "algorithm": "eclat",
        "implementation": "Vertical TID-Set Equivalence Class Traversal (ECLAT)",
        "total_transactions": n_tx,
        "min_support_threshold": config.min_support,
        "effective_min_support": round(min_supp, 8),
        "effective_min_count": min_count,
        "frequent_singletons": len(freq_singletons),
        "total_frequent_itemsets": len(records),
        "candidates_evaluated": candidates_evaluated,
        "truncated": truncated,
    }
    return records, support_counts, diagnostics
