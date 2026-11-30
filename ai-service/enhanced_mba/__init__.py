"""
BasketIQ Phase 6 Enhanced Market Basket Analysis (MBA) & Composite Business Value Score (BVS).
Integrates Phase 4 FP-Growth/ECLAT rules with Phase 5 customer/temporal intelligence,
estimated profitability, temporal stability, and novelty into a reproducible,
evidence-aware multi-objective scoring engine.
"""

from .config import (
    PHASE6_SCHEMA_VERSION,
    DEFAULT_PHASE6_ARTIFACT_ROOT,
    WEIGHT_PROFILES,
    BVSWeightProfile,
    EnhancedMBAConfig,
    get_weight_profile,
)
from .candidates import generate_eligible_candidates
from .scoring import compute_composite_bvs, validate_bvs_weights
from .ranking import rank_recommendations
from .validation import (
    validate_bvs_fixture,
    validate_profitability_fixture,
    validate_stability_fixture,
    validate_novelty_fixture,
)
from .service import EnhancedMBAService, enhanced_mba_service

__all__ = [
    "PHASE6_SCHEMA_VERSION",
    "DEFAULT_PHASE6_ARTIFACT_ROOT",
    "WEIGHT_PROFILES",
    "BVSWeightProfile",
    "EnhancedMBAConfig",
    "get_weight_profile",
    "generate_eligible_candidates",
    "compute_composite_bvs",
    "validate_bvs_weights",
    "rank_recommendations",
    "validate_bvs_fixture",
    "validate_profitability_fixture",
    "validate_stability_fixture",
    "validate_novelty_fixture",
    "EnhancedMBAService",
    "enhanced_mba_service",
]
