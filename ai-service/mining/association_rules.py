"""
Directional Association-Rule Generator from Verified Frequent Itemsets.
Guarantees disjoint non-empty antecedent/consequent pairs, zero self-recommendations,
and deterministic ordering without truncating metrics prematurely.
"""

import hashlib
from itertools import combinations
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

from .config import MiningConfig
from .metrics import compute_rule_metrics


def _make_rule_id(dataset_id: str, algorithm: str, antecedent: Tuple[str, ...], consequent: Tuple[str, ...]) -> str:
    sig = f"{dataset_id}|{algorithm}|{'+'.join(antecedent)}=>{'+'.join(consequent)}"
    digest = hashlib.sha256(sig.encode("utf-8")).hexdigest()[:12].upper()
    prefix = "FPG" if algorithm == "fp_growth" else "ECL"
    return f"RULE-{prefix}-{digest}"


def generate_association_rules(
    support_counts: Dict[FrozenSet[str], int],
    total_transactions: int,
    config: MiningConfig,
    product_metadata: Optional[Dict[str, Dict[str, Any]]] = None,
    provenance: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Generate directional association rules A -> B from frequent itemsets (|A U B| >= 2):
      - A != empty, B != empty, A intersect B == empty
      - 1 <= |A| <= max_antecedent_length, 1 <= |B| <= max_consequent_length
      - All metrics calculated strictly from exact integer counts in support_counts.
    """
    if total_transactions <= 0 or not support_counts:
        return [], {
            "total_rules_before_cap": 0,
            "rules_returned": 0,
            "rules_truncated": False,
        }

    meta = product_metadata or {}
    prov = provenance or {"is_synthetic": True}
    is_synthetic = bool(prov.get("is_synthetic", True))
    seen_pairs = set()
    rules: List[Dict[str, Any]] = []

    min_conf = config.min_confidence
    min_lift = config.min_lift

    multi_itemsets = sorted(
        [(sorted(fs), cnt) for fs, cnt in support_counts.items() if len(fs) >= 2],
        key=lambda x: (len(x[0]), x[0]),
    )

    for ordered_items, combined_count in multi_itemsets:
        k = len(ordered_items)
        max_ant_len = min(config.max_antecedent_length, k - 1)
        for ant_len in range(1, max_ant_len + 1):
            cons_len = k - ant_len
            if cons_len < 1 or cons_len > config.max_consequent_length:
                continue
            for ant_tuple in combinations(ordered_items, ant_len):
                ant_fs = frozenset(ant_tuple)
                cons_fs = frozenset(ordered_items) - ant_fs
                if not cons_fs or ant_fs.intersection(cons_fs):
                    continue
                cons_tuple = tuple(sorted(cons_fs))
                pair_key = (ant_tuple, cons_tuple)
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)

                ant_count = support_counts.get(ant_fs)
                cons_count = support_counts.get(cons_fs)
                if ant_count is None or cons_count is None:
                    # Downward closure guarantee check: missing subset would mean invalid itemset closure
                    continue

                m = compute_rule_metrics(
                    total_transactions=total_transactions,
                    antecedent_count=ant_count,
                    consequent_count=cons_count,
                    combined_count=combined_count,
                )
                conf = m["confidence"]
                lift = m["lift"]
                if conf is None or conf < min_conf - 1e-12:
                    continue
                if lift is None or lift < min_lift - 1e-12:
                    continue

                ant_names = [meta.get(cid, {}).get("product_name", cid) for cid in ant_tuple]
                cons_names = [meta.get(cid, {}).get("product_name", cid) for cid in cons_tuple]

                rules.append({
                    "rule_id": _make_rule_id(config.dataset_id, config.algorithm, ant_tuple, cons_tuple),
                    "dataset_id": config.dataset_id,
                    "algorithm": config.algorithm,
                    "is_synthetic": is_synthetic,
                    "antecedent": list(ant_tuple),
                    "consequent": list(cons_tuple),
                    "antecedent_names": ant_names,
                    "consequent_names": cons_names,
                    "antecedent_length": len(ant_tuple),
                    "consequent_length": len(cons_tuple),
                    **m,
                })

    # Traditional MBA deterministic ordering: confidence desc, lift desc, support desc, rule_id asc
    rules.sort(
        key=lambda r: (
            -float(r["confidence"]),
            -float(r["lift"]),
            -float(r["support"]),
            r["antecedent"],
            r["consequent"],
        )
    )

    total_before_cap = len(rules)
    truncated = False
    if config.max_rules is not None and len(rules) > config.max_rules:
        rules = rules[: config.max_rules]
        truncated = True

    return rules, {
        "total_rules_before_cap": total_before_cap,
        "rules_returned": len(rules),
        "rules_truncated": truncated,
    }
