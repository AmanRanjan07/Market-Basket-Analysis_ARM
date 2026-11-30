"""
Hand-Calculated Mathematical Fixtures for Phase 6 BVS, Missing Components,
Profitability, Association Stability, and Novelty (Sections 28, 29, 30).
"""

import math
from typing import Any, Dict

from .config import get_weight_profile
from .novelty import compute_self_information
from .profitability import compute_product_margin_metrics
from .scoring import compute_composite_bvs
from .stability import compute_rule_stability_from_windows


def validate_bvs_fixture() -> Dict[str, Any]:
    """
    Section 28 exact hand-calculated BVS fixture:
      A=0.85, R=0.90, P=0.65, S=0.75, N=0.50, T=0.80
      Weights: 0.30, 0.25, 0.15, 0.10, 0.10, 0.10
      Expected contributions: 0.255, 0.225, 0.0975, 0.075, 0.050, 0.080
      Expected BVS = 0.7825 (78.25 / 100)
    Plus missing customer_relevance renormalization check:
      Available weights sum = 0.75 -> effective weight for A = 0.30/0.75 = 0.40
    """
    balanced = get_weight_profile("balanced")
    res = compute_composite_bvs(
        {
            "association_strength": 0.85,
            "customer_relevance": 0.90,
            "profitability": 0.65,
            "stability": 0.75,
            "novelty": 0.50,
            "temporal_relevance": 0.80,
        },
        balanced,
    )
    assert res["valid"] is True
    assert math.isclose(res["bvs"], 0.7825, rel_tol=0.0, abs_tol=1e-12), res
    assert res["bvs_100"] == 78.25
    expected_c = {
        "association_strength": 0.255,
        "customer_relevance": 0.225,
        "profitability": 0.0975,
        "stability": 0.075,
        "novelty": 0.050,
        "temporal_relevance": 0.080,
    }
    for k, exp in expected_c.items():
        assert math.isclose(res["contributions"][k], exp, rel_tol=0.0, abs_tol=1e-12), (k, res["contributions"][k], exp)

    # Missing customer_relevance renormalization
    res_missing_r = compute_composite_bvs(
        {
            "association_strength": 0.85,
            "customer_relevance": None,
            "profitability": 0.65,
            "stability": 0.75,
            "novelty": 0.50,
            "temporal_relevance": 0.80,
        },
        balanced,
    )
    assert res_missing_r["renormalized"] is True
    assert math.isclose(res_missing_r["evidence_coverage"], 0.75, abs_tol=1e-12)
    assert res_missing_r["contributions"]["customer_relevance"] is None
    assert math.isclose(res_missing_r["effective_weights"]["association_strength"], 0.30 / 0.75, abs_tol=1e-12)
    # Expected sum: (0.255 + 0.0975 + 0.075 + 0.050 + 0.080) / 0.75 = 0.5575 / 0.75 = 0.7433333333...
    assert math.isclose(res_missing_r["bvs"], 0.5575 / 0.75, abs_tol=1e-12)

    return {
        "fixture_name": "section_28_bvs_exact",
        "full_bvs": res["bvs"],
        "full_bvs_100": res["bvs_100"],
        "missing_r_bvs": round(res_missing_r["bvs"], 6),
        "missing_r_evidence_coverage": res_missing_r["evidence_coverage"],
        "all_checks_passed": True,
    }


def validate_profitability_fixture() -> Dict[str, Any]:
    """Section 29 exact fixture: Price=200, Cost=150 -> Gross profit=50, Ratio=0.25, Margin=25%."""
    m = compute_product_margin_metrics(200.0, 150.0, "SYNTHETIC_DEMO")
    assert m["available"] is True
    assert m["estimated_unit_gross_profit"] == 50.0
    assert math.isclose(m["estimated_gross_margin_ratio"], 0.25, abs_tol=1e-12)
    assert m["estimated_gross_margin_pct"] == 25.0

    m_zero = compute_product_margin_metrics(0.0, 50.0)
    m_missing = compute_product_margin_metrics(200.0, None)
    m_neg = compute_product_margin_metrics(100.0, 120.0)
    assert m_zero["available"] is False
    assert m_missing["available"] is False
    assert m_neg["is_negative_margin"] is True and m_neg["estimated_unit_gross_profit"] == -20.0

    return {
        "fixture_name": "section_29_profitability_exact",
        "unit_gross_profit": m["estimated_unit_gross_profit"],
        "gross_margin_ratio": m["estimated_gross_margin_ratio"],
        "gross_margin_pct": m["estimated_gross_margin_pct"],
        "all_checks_passed": True,
    }


def validate_stability_fixture() -> Dict[str, Any]:
    """
    Section 30 stability fixture:
      4 identical windows each having 5 orders with A -> B in 4/5 (conf=0.80, lift>1.0)
      => coverage=1.0, std_conf=0.0, conf_consistency=1.0, pos_persistence=1.0 => S = 1.0.
      Vs rule in only 1 supported window -> unavailable (insufficient supported windows).
    """
    rule_stable = {"rule_id": "R1", "antecedent": ["A"], "consequent": ["B"]}
    rule_single = {"rule_id": "R2", "antecedent": ["C"], "consequent": ["D"]}
    base_win = [
        frozenset({"A", "B"}),
        frozenset({"A", "B"}),
        frozenset({"A", "B"}),
        frozenset({"A", "B"}),
        frozenset({"A"}),
        frozenset({"X"}),
        frozenset({"Y"}),
    ]
    w1 = list(base_win) + [frozenset({"C", "D"})] * 5
    windows = [w1, list(base_win), list(base_win), list(base_win)]
    res = compute_rule_stability_from_windows(windows, [rule_stable, rule_single], min_window_ant_count=5, min_supported_windows=2)
    assert res["R1"]["available"] is True
    assert math.isclose(res["R1"]["score"], 1.0, abs_tol=1e-12)
    assert res["R2"]["available"] is False

    return {
        "fixture_name": "section_30_stability_exact",
        "consistent_rule_stability": res["R1"]["score"],
        "single_window_rule_available": res["R2"]["available"],
        "all_checks_passed": True,
    }


def validate_novelty_fixture() -> Dict[str, Any]:
    """Section 30 novelty fixture: P(A)=0.25 -> 2 bits, P(B)=0.0625 -> 4 bits."""
    bits_a = compute_self_information(0.25)
    bits_b = compute_self_information(0.0625)
    assert math.isclose(bits_a, 2.0, abs_tol=1e-12)
    assert math.isclose(bits_b, 4.0, abs_tol=1e-12)
    assert bits_b > bits_a
    return {
        "fixture_name": "section_30_novelty_exact",
        "product_a_bits": bits_a,
        "product_b_bits": bits_b,
        "all_checks_passed": True,
    }
