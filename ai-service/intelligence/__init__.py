"""
BasketIQ Phase 5 Customer Behavioural Intelligence, RFM Segmentation,
K-Means Clustering, Affinity & Temporal Purchase Analytics Package.
Zero PII exported; operates strictly on training partitions unless serving isolated live auth queries.
"""

from .config import (
    PHASE5_SCHEMA_VERSION,
    DEFAULT_PHASE5_ARTIFACT_ROOT,
    IntelligenceConfig,
    map_hour_to_period,
    map_month_to_season,
)
from .loader import LoadedIntelligenceData, load_training_intelligence_data
from .customer_profiles import build_customer_profiles
from .rfm import compute_rfm_and_segments
from .clustering import fit_kmeans_segmentation, predict_nearest_centroid
from .segmentation import compare_rfm_and_kmeans
from .affinity import compute_customer_and_segment_affinities
from .temporal import compute_temporal_intelligence
from .relevance import compute_relevance_features, resolve_cold_start_profile
from .artifacts import (
    Phase5ArtifactError,
    save_phase5_artifacts,
    load_phase5_artifact,
    list_phase5_datasets,
)
from .validation import validate_rfm_fixture, validate_temporal_fixture
from .service import CustomerIntelligenceService, intelligence_service

__all__ = [
    "PHASE5_SCHEMA_VERSION",
    "DEFAULT_PHASE5_ARTIFACT_ROOT",
    "IntelligenceConfig",
    "map_hour_to_period",
    "map_month_to_season",
    "LoadedIntelligenceData",
    "load_training_intelligence_data",
    "build_customer_profiles",
    "compute_rfm_and_segments",
    "fit_kmeans_segmentation",
    "predict_nearest_centroid",
    "compare_rfm_and_kmeans",
    "compute_customer_and_segment_affinities",
    "compute_temporal_intelligence",
    "compute_relevance_features",
    "resolve_cold_start_profile",
    "Phase5ArtifactError",
    "save_phase5_artifacts",
    "load_phase5_artifact",
    "list_phase5_datasets",
    "validate_rfm_fixture",
    "validate_temporal_fixture",
    "CustomerIntelligenceService",
    "intelligence_service",
]
