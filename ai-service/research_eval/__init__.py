"""Phase 9 Scientific Research Evaluation & Retail Intelligence Package."""

from .leakage_audit import run_pretest_leakage_audit
from .protocol import freeze_experimental_protocol
from .evaluator import run_final_held_out_evaluation
from .service import research_dashboard_service, sanitize_csv_cell, validate_dataset_id

__all__ = [
    "freeze_experimental_protocol",
    "research_dashboard_service",
    "run_final_held_out_evaluation",
    "run_pretest_leakage_audit",
    "sanitize_csv_cell",
    "validate_dataset_id",
]
