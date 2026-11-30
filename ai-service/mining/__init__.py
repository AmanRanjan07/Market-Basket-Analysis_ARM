"""
BasketIQ Phase 4 Market Basket Analysis & Association-Rule Mining Package.
Provides genuine FP-Growth, vertical TID-set ECLAT, exact association metrics,
parity & mathematical fixture validation, benchmarking, versioned artifacts,
and traditional MBA rule lookup without leaking held-out test transactions.
"""

from .config import MiningConfig, ALLOWED_ALGORITHMS, ALLOWED_DATASETS, DEFAULT_ARTIFACT_ROOT
from .transaction_loader import LoadedTransactions, load_training_transactions, load_transactions_from_baskets
from .encoding import EncodedTransactions, encode_for_fp_growth, build_vertical_tid_sets
from .fp_growth import mine_frequent_itemsets_fpgrowth
from .eclat import mine_frequent_itemsets_eclat
from .metrics import compute_rule_metrics, is_valid_finite_number
from .association_rules import generate_association_rules
from .validation import (
    validate_hand_calculated_fixtures,
    compare_fp_growth_vs_eclat,
)
from .artifacts import (
    PHASE4_SCHEMA_VERSION,
    ArtifactValidationError,
    save_mining_artifacts,
    load_mining_artifacts,
    save_comparison_artifact,
    save_threshold_analysis_artifact,
    list_available_datasets,
)
from .rule_index import RuleIndex
from .service import TraditionalMBAService, mba_service

__all__ = [
    "MiningConfig",
    "ALLOWED_ALGORITHMS",
    "ALLOWED_DATASETS",
    "DEFAULT_ARTIFACT_ROOT",
    "LoadedTransactions",
    "load_training_transactions",
    "load_transactions_from_baskets",
    "EncodedTransactions",
    "encode_for_fp_growth",
    "build_vertical_tid_sets",
    "mine_frequent_itemsets_fpgrowth",
    "mine_frequent_itemsets_eclat",
    "compute_rule_metrics",
    "is_valid_finite_number",
    "generate_association_rules",
    "validate_hand_calculated_fixtures",
    "compare_fp_growth_vs_eclat",
    "PHASE4_SCHEMA_VERSION",
    "ArtifactValidationError",
    "save_mining_artifacts",
    "load_mining_artifacts",
    "save_comparison_artifact",
    "save_threshold_analysis_artifact",
    "list_available_datasets",
    "RuleIndex",
    "TraditionalMBAService",
    "mba_service",
]
