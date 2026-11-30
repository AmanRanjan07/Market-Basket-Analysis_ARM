"""
Mathematical Hand-Calculated Fixtures & FP-Growth vs. ECLAT Algorithm Parity Verification.
"""

import math
from typing import Any, Dict, List

from .association_rules import generate_association_rules
from .config import MiningConfig
from .eclat import mine_frequent_itemsets_eclat
from .encoding import encode_transactions
from .fp_growth import mine_frequent_itemsets_fpgrowth
from .transaction_loader import LoadedTransactions, load_transactions_from_baskets


def compare_fp_growth_vs_eclat(
    loaded: LoadedTransactions,
    min_support: float = 0.01,
    min_confidence: float = 0.20,
    min_lift: float = 1.0,
    max_itemset_length: int = 3,
    max_antecedent_length: int = 2,
    max_consequent_length: int = 1,
    max_rules: int = 100000,
    tol: float = 1e-12,
) -> Dict[str, Any]:
    """
    Execute FP-Growth and ECLAT on the identical LoadedTransactions and configuration,
    returning full parity verification counts and any discrepancies.
    """
    enc = encode_transactions(loaded.transactions)

    fp_cfg = MiningConfig(
        algorithm="fp_growth",
        dataset_id=loaded.dataset_id,
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
        max_itemset_length=max_itemset_length,
        max_antecedent_length=max_antecedent_length,
        max_consequent_length=max_consequent_length,
        max_rules=max_rules,
    )
    ec_cfg = fp_cfg.model_copy(update={"algorithm": "eclat"})

    fp_itemsets, fp_counts, fp_diag = mine_frequent_itemsets_fpgrowth(loaded.transactions, fp_cfg, encoded=enc)
    ec_itemsets, ec_counts, ec_diag = mine_frequent_itemsets_eclat(loaded.transactions, ec_cfg, encoded=enc)

    fp_rules, fp_rule_diag = generate_association_rules(
        fp_counts, loaded.total_transactions, fp_cfg, loaded.product_metadata, loaded.provenance
    )
    ec_rules, ec_rule_diag = generate_association_rules(
        ec_counts, loaded.total_transactions, ec_cfg, loaded.product_metadata, loaded.provenance
    )

    fp_keys = set(fp_counts.keys())
    ec_keys = set(ec_counts.keys())
    missing_from_fp = sorted([sorted(fs) for fs in (ec_keys - fp_keys)])
    missing_from_eclat = sorted([sorted(fs) for fs in (fp_keys - ec_keys)])
    matching_itemsets = fp_keys.intersection(ec_keys)

    count_discrepancies: List[Dict[str, Any]] = []
    for fs in sorted(matching_itemsets, key=lambda x: (len(x), sorted(x))):
        if fp_counts[fs] != ec_counts[fs]:
            count_discrepancies.append({
                "itemset": sorted(fs),
                "fp_growth_count": fp_counts[fs],
                "eclat_count": ec_counts[fs],
            })

    fp_rule_map = {(tuple(r["antecedent"]), tuple(r["consequent"])): r for r in fp_rules}
    ec_rule_map = {(tuple(r["antecedent"]), tuple(r["consequent"])): r for r in ec_rules}
    fp_rule_keys = set(fp_rule_map.keys())
    ec_rule_keys = set(ec_rule_map.keys())

    missing_rules_from_fp = [
        {"antecedent": list(a), "consequent": list(b)} for (a, b) in sorted(ec_rule_keys - fp_rule_keys)
    ]
    missing_rules_from_eclat = [
        {"antecedent": list(a), "consequent": list(b)} for (a, b) in sorted(fp_rule_keys - ec_rule_keys)
    ]

    metric_discrepancies: List[Dict[str, Any]] = []
    for key in sorted(fp_rule_keys.intersection(ec_rule_keys)):
        rf = fp_rule_map[key]
        re_ = ec_rule_map[key]
        for field in ("support", "confidence", "lift", "leverage", "conviction"):
            v1 = rf[field]
            v2 = re_[field]
            if (v1 is None) != (v2 is None):
                metric_discrepancies.append({"rule": [list(key[0]), list(key[1])], "field": field, "fp": v1, "eclat": v2})
            elif v1 is not None and abs(float(v1) - float(v2)) > tol:
                metric_discrepancies.append({"rule": [list(key[0]), list(key[1])], "field": field, "fp": v1, "eclat": v2})

    itemset_parity = (
        len(missing_from_fp) == 0
        and len(missing_from_eclat) == 0
        and len(count_discrepancies) == 0
    )
    rule_parity = (
        len(missing_rules_from_fp) == 0
        and len(missing_rules_from_eclat) == 0
        and len(metric_discrepancies) == 0
    )

    return {
        "dataset_id": loaded.dataset_id,
        "total_training_transactions": loaded.total_transactions,
        "min_support": min_support,
        "min_confidence": min_confidence,
        "min_lift": min_lift,
        "max_itemset_length": max_itemset_length,
        "fp_growth_itemset_count": len(fp_itemsets),
        "eclat_itemset_count": len(ec_itemsets),
        "matching_itemset_count": len(matching_itemsets),
        "missing_from_fp_growth": missing_from_fp,
        "missing_from_eclat": missing_from_eclat,
        "support_count_discrepancies": count_discrepancies,
        "fp_growth_rule_count": len(fp_rules),
        "eclat_rule_count": len(ec_rules),
        "missing_rules_from_fp_growth": missing_rules_from_fp,
        "missing_rules_from_eclat": missing_rules_from_eclat,
        "metric_discrepancies": metric_discrepancies,
        "itemset_parity_passed": itemset_parity,
        "rule_parity_passed": rule_parity,
        "parity_passed": bool(itemset_parity and rule_parity),
        "truncated": bool(fp_diag.get("truncated") or ec_diag.get("truncated") or fp_rule_diag.get("rules_truncated") or ec_rule_diag.get("rules_truncated")),
    }


def validate_hand_calculated_fixtures() -> Dict[str, Any]:
    """
    Validate both FP-Growth and ECLAT against hand-calculated exact mathematical fixtures
    from Section 14 (5-transaction Bread/Butter/Milk fixture plus additional structural fixtures).
    """
    fixture_baskets = [
        ["Bread", "Butter", "Milk"],
        ["Bread", "Butter"],
        ["Bread", "Milk"],
        ["Butter", "Milk"],
        ["Bread", "Butter", "Milk"],
    ]
    loaded = load_transactions_from_baskets(fixture_baskets, dataset_id="hand_calc_fixture")
    parity = compare_fp_growth_vs_eclat(
        loaded,
        min_support=0.40,
        min_confidence=0.10,
        min_lift=0.0,
        max_itemset_length=3,
        max_antecedent_length=2,
        max_consequent_length=1,
    )
    if not parity["parity_passed"]:
        raise AssertionError(f"Parity failed on hand-calculated fixture: {parity}")

    cfg = MiningConfig(
        algorithm="fp_growth",
        dataset_id="hand_calc_fixture",
        min_support=0.40,
        min_confidence=0.10,
        min_lift=0.0,
        max_itemset_length=3,
    )
    _, counts, _ = mine_frequent_itemsets_fpgrowth(loaded.transactions, cfg)
    expected_counts = {
        frozenset({"Bread"}): 4,
        frozenset({"Butter"}): 4,
        frozenset({"Milk"}): 4,
        frozenset({"Bread", "Butter"}): 3,
        frozenset({"Bread", "Milk"}): 3,
        frozenset({"Butter", "Milk"}): 3,
        frozenset({"Bread", "Butter", "Milk"}): 2,
    }
    for fs, exp in expected_counts.items():
        if counts.get(fs) != exp:
            raise AssertionError(f"Expected count({sorted(fs)})={exp}, got {counts.get(fs)}")

    rules, _ = generate_association_rules(counts, 5, cfg)
    bread_butter = next(r for r in rules if r["antecedent"] == ["Bread"] and r["consequent"] == ["Butter"])
    checks = {
        "support": (bread_butter["support"], 0.60),
        "confidence": (bread_butter["confidence"], 0.75),
        "lift": (bread_butter["lift"], 0.9375),
        "leverage": (bread_butter["leverage"], -0.04),
        "conviction": (bread_butter["conviction"], 0.80),
    }
    for metric_name, (actual, expected) in checks.items():
        if actual is None or not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-12):
            raise AssertionError(f"Hand calculation mismatch on {metric_name}: actual={actual}, expected={expected}")

    return {
        "fixture_name": "5_transaction_bread_butter_milk",
        "total_transactions": 5,
        "itemsets_verified": len(expected_counts),
        "parity_passed": parity["parity_passed"],
        "bread_to_butter_metrics": {k: checks[k][0] for k in checks},
        "all_checks_passed": True,
    }
