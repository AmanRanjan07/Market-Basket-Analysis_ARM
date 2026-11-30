"""Validated BVS weight profiles, sub-weights, and Phase 6 configuration."""

import hashlib
import json
import math
from pathlib import Path
from typing import Dict, Optional
from pydantic import BaseModel, Field, model_validator

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_PHASE6_ARTIFACT_ROOT = ROOT_DIR / "data" / "artifacts" / "phase6"
DEFAULT_PHASE4_ARTIFACT_ROOT = ROOT_DIR / "data" / "artifacts" / "phase4"
DEFAULT_PHASE5_ARTIFACT_ROOT = ROOT_DIR / "data" / "artifacts" / "phase5"
DEFAULT_CATALOGUE_PATH = ROOT_DIR / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

PHASE6_SCHEMA_VERSION = "6.0.0"

COMPONENT_KEYS = (
    "association_strength",
    "customer_relevance",
    "profitability",
    "stability",
    "novelty",
    "temporal_relevance",
)


class BVSWeightProfile(BaseModel):
    name: str
    description: str
    association_strength: float = Field(ge=0.0, le=1.0)
    customer_relevance: float = Field(ge=0.0, le=1.0)
    profitability: float = Field(ge=0.0, le=1.0)
    stability: float = Field(ge=0.0, le=1.0)
    novelty: float = Field(ge=0.0, le=1.0)
    temporal_relevance: float = Field(ge=0.0, le=1.0)
    is_calibrated_finding: bool = False

    @model_validator(mode="after")
    def _validate_sum(self) -> "BVSWeightProfile":
        weights = self.as_dict()
        for k, v in weights.items():
            if not math.isfinite(v) or v < 0.0:
                raise ValueError(f"Weight '{k}' must be finite and non-negative")
        total = sum(weights.values())
        if not math.isclose(total, 1.0, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f"BVS weights must sum to 1.0 (got {total:.8f})")
        return self

    def as_dict(self) -> Dict[str, float]:
        return {
            "association_strength": float(self.association_strength),
            "customer_relevance": float(self.customer_relevance),
            "profitability": float(self.profitability),
            "stability": float(self.stability),
            "novelty": float(self.novelty),
            "temporal_relevance": float(self.temporal_relevance),
        }

    def config_hash(self) -> str:
        payload = json.dumps({"name": self.name, **self.as_dict()}, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


WEIGHT_PROFILES: Dict[str, BVSWeightProfile] = {
    "balanced": BVSWeightProfile(
        name="balanced",
        description="Initial illustrative balanced multi-objective assumption across association, customer relevance, profitability, stability, novelty, and temporal fit.",
        association_strength=0.30,
        customer_relevance=0.25,
        profitability=0.15,
        stability=0.10,
        novelty=0.10,
        temporal_relevance=0.10,
    ),
    "relevance_oriented": BVSWeightProfile(
        name="relevance_oriented",
        description="Illustrative customer-first weighting emphasizing prior customer/category affinity.",
        association_strength=0.30,
        customer_relevance=0.40,
        profitability=0.05,
        stability=0.10,
        novelty=0.05,
        temporal_relevance=0.10,
    ),
    "business_oriented": BVSWeightProfile(
        name="business_oriented",
        description="Illustrative margin- and stability-aware retail merchandising assumption.",
        association_strength=0.30,
        customer_relevance=0.20,
        profitability=0.25,
        stability=0.15,
        novelty=0.05,
        temporal_relevance=0.05,
    ),
    "discovery_oriented": BVSWeightProfile(
        name="discovery_oriented",
        description="Illustrative discovery assumption emphasizing global/personal novelty within eligible rules.",
        association_strength=0.30,
        customer_relevance=0.20,
        profitability=0.10,
        stability=0.10,
        novelty=0.20,
        temporal_relevance=0.10,
    ),
}


def get_weight_profile(name: str = "balanced") -> BVSWeightProfile:
    key = (name or "balanced").strip().lower()
    if key not in WEIGHT_PROFILES:
        raise ValueError(f"Unknown BVS weight configuration '{name}'. Available: {sorted(WEIGHT_PROFILES.keys())}")
    return WEIGHT_PROFILES[key]


class EnhancedMBAConfig(BaseModel):
    dataset_id: str = "basketiq_synthetic"
    algorithm: str = "fp_growth"
    weight_profile: str = "balanced"
    # Association strength sub-weights (must sum to 1.0)
    assoc_alpha_support: float = 0.20
    assoc_beta_confidence: float = 0.40
    assoc_gamma_lift: float = 0.40
    # Customer relevance sub-weights (sum to 1.0)
    rel_w_product: float = 0.35
    rel_w_category: float = 0.30
    rel_w_segment: float = 0.20
    rel_w_recency: float = 0.15
    limited_history_shrinkage_k: float = 3.0
    # Profitability sub-weights (sum to 1.0)
    prof_w_unit_profit: float = 0.50
    prof_w_margin_ratio: float = 0.50
    # Stability configuration
    stability_num_windows: int = 4
    stability_min_window_antecedent_count: int = 5
    stability_min_supported_windows: int = 2
    # Novelty smoothing & blend
    novelty_laplace_alpha: float = 1.0
    novelty_min_global_support_count: int = 5
    novelty_w_global: float = 0.60
    novelty_w_customer_unfamiliarity: float = 0.40
    # Minimum rule support safeguard & missing-component rule
    require_association_strength: bool = True
    artifact_root: Optional[Path] = None
