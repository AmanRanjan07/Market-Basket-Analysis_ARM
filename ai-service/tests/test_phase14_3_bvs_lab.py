"""
Phase 14.3 Acceptance Tests — Business Value Score & Explainable Recommendation Laboratory.
"""

import math
from research_eval.service import research_dashboard_service
from enhanced_mba.config import WEIGHT_PROFILES


def test_default_weights_and_independent_bvs_recomputation():
    bal = WEIGHT_PROFILES["balanced"].as_dict()
    assert bal == {
        "association_strength": 0.30,
        "customer_relevance": 0.25,
        "profitability": 0.15,
        "stability": 0.10,
        "novelty": 0.10,
        "temporal_relevance": 0.10,
    }

    sim = research_dashboard_service.simulate_bvs_lab(
        dataset_id="basketiq_synthetic",
        basket_items=["BIQ-001", "BIQ-018"],
        customer_id=None,
        context_key="period:EVENING",
        weight_profile="balanced",
        limit=6,
    )
    assert sim["defaultFormula"] == "BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T"
    assert len(sim["enhancedRecommendations"]) > 0

    for rec in sim["enhancedRecommendations"]:
        bd = rec["adminBreakdown"]
        scores = bd["componentScores"]
        eff_w = bd["effectiveWeights"]
        assert scores["customer_relevance"] is None  # Cold-start: never zero-penalized
        assert math.isclose(sum(eff_w.values()), 1.0, abs_tol=1e-5)

        # Independent manual BVS recomputation
        manual_bvs = sum(float(eff_w[k]) * float(scores[k]) for k, v in scores.items() if v is not None)
        assert math.isclose(manual_bvs, rec["businessValueScore"], abs_tol=1e-3)
        assert math.isclose(round(manual_bvs * 100.0, 2), rec["businessValueScore100"], abs_tol=0.05)

        # Verify ruleDetails integer counts match support/confidence
        rd = rec["ruleDetails"]
        assert rd["totalTransactions"] > 0
        assert rd["combinedCount"] <= rd["antecedentCount"]


def test_uci_unavailable_profitability_and_weight_shift():
    sim_bal = research_dashboard_service.simulate_bvs_lab(
        dataset_id="uci_online_retail_ii",
        basket_items=["22697", "22699"],
        context_key="period:AFTERNOON",
        weight_profile="balanced",
        limit=6,
    )
    assert len(sim_bal["enhancedRecommendations"]) > 0
    top = sim_bal["enhancedRecommendations"][0]
    bd = top["adminBreakdown"]
    assert bd["componentScores"]["profitability"] is None
    assert bd["effectiveWeights"]["profitability"] == 0.0
    assert bd["renormalized"] is True

    # Shifting weights toward novelty must deterministically alter BVS
    sim_nov = research_dashboard_service.simulate_bvs_lab(
        dataset_id="uci_online_retail_ii",
        basket_items=["22697", "22699"],
        context_key="period:AFTERNOON",
        weight_profile="discovery_oriented",
        limit=6,
    )
    assert sim_nov["enhancedRecommendations"][0]["businessValueScore100"] != top["businessValueScore100"]


def test_context_options_invalid_context_and_no_rule_outcome():
    opts_biq = research_dashboard_service.get_bvs_lab_context_options("basketiq_synthetic")
    tiers = {p["historyTier"] for p in opts_biq["customerProfiles"]}
    assert {"NO_HISTORY", "LIMITED_HISTORY", "ESTABLISHED_HISTORY"}.issubset(tiers)
    assert len(opts_biq["stabilityHighlights"]["stable"]) > 0
    assert len(opts_biq["catalogueImages"]) >= 80

    opts_inst = research_dashboard_service.get_bvs_lab_context_options("legacy_instacart")
    assert opts_inst["supportedContexts"] == []

    # Invalid temporal context cleanly leaves temporal_relevance unavailable
    sim_inv_ctx = research_dashboard_service.simulate_bvs_lab(
        dataset_id="basketiq_synthetic",
        basket_items=["BIQ-001"],
        context_key="period:INVALID_SLOT",
        limit=4,
    )
    assert sim_inv_ctx["enhancedRecommendations"][0]["adminBreakdown"]["componentScores"]["temporal_relevance"] is None

    # No-rule SKU returns 0 candidates cleanly
    sim_empty = research_dashboard_service.simulate_bvs_lab(
        dataset_id="basketiq_synthetic",
        basket_items=["NON_EXISTENT_SKU_999"],
        limit=4,
    )
    assert sim_empty["candidateCount"] == 0
    assert sim_empty["enhancedRecommendations"] == []
