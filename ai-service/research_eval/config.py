"""Frozen Phase 9 experimental protocol configuration and safe artifact paths."""

from __future__ import annotations

from pathlib import Path

AI_SERVICE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = AI_SERVICE_DIR.parent

DATA_RAW_DIR = ROOT_DIR / "data" / "raw"
DATA_PROCESSED_DIR = ROOT_DIR / "data" / "processed"
PHASE4_ARTIFACTS_DIR = ROOT_DIR / "data" / "artifacts" / "phase4"
PHASE5_ARTIFACTS_DIR = ROOT_DIR / "data" / "artifacts" / "phase5"
PHASE6_ARTIFACTS_DIR = ROOT_DIR / "data" / "artifacts" / "phase6"
PHASE9_ARTIFACTS_DIR = ROOT_DIR / "data" / "artifacts" / "phase9"
CATALOGUE_PATH = ROOT_DIR / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

PROTOCOL_VERSION = "9.0.0"
EXPERIMENT_ID = "BASKETIQ-EXP-PHASE9-FINAL"
BOOTSTRAP_SEED = 20261126
BOOTSTRAP_REPLICATES = 2000
EVAL_TOP_KS = (3, 5, 10)
ALLOWED_DATASETS = ("basketiq_synthetic", "legacy_instacart", "uci_online_retail_ii")
