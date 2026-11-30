"""Configuration and strict isolation constants for UCI Online Retail II (Dataset B)."""

from __future__ import annotations

from pathlib import Path

AI_SERVICE_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = AI_SERVICE_DIR.parent

DATASET_ID = "uci_online_retail_ii"
EXPERIMENT_ID = "BASKETIQ-EXP-PHASE9-1-UCI-EXTERNAL"
PROTOCOL_VERSION = "9.1.0"

RAW_XLSX_PATH = REPO_ROOT / "data" / "external" / "uci_online_retail_ii" / "raw" / "online_retail_II.xlsx"
RAW_ARCHIVE_PATH = REPO_ROOT / "data" / "external" / "uci_online_retail_ii" / "raw" / "online_retail_ii.zip"
PROVENANCE_META_PATH = REPO_ROOT / "data" / "external" / "uci_online_retail_ii" / "uci_provenance_metadata.json"

DATA_PROCESSED_DIR = REPO_ROOT / "data" / "processed" / "uci_online_retail_ii_clean"
PHASE4_EXT_DIR = REPO_ROOT / "data" / "artifacts" / "phase4" / DATASET_ID
PHASE5_EXT_DIR = REPO_ROOT / "data" / "artifacts" / "phase5" / DATASET_ID
PHASE6_EXT_DIR = REPO_ROOT / "data" / "artifacts" / "phase6" / DATASET_ID
PHASE9_EXT_DIR = REPO_ROOT / "data" / "artifacts" / "phase9" / DATASET_ID

# Documented non-merchandise / administrative / fee StockCodes in UCI Online Retail II
NON_MERCHANDISE_STOCK_CODES = frozenset({
    "POST",
    "DOT",
    "M",
    "BANK CHARGES",
    "D",
    "CRUK",
    "ADJUST",
    "ADJUST2",
    "C2",
    "AMAZONFEE",
    "B",
    "S",
    "PADS",
    "TEST001",
    "TEST002",
    "SP1002",
    "GIFT",
})


def is_non_merchandise_stock_code(stock_code: str) -> bool:
    code = (stock_code or "").strip().upper()
    return code in NON_MERCHANDISE_STOCK_CODES or code.startswith("GIFT_")

# Temporal boundaries applied to UK retailer timestamps (Europe/London documented naive local UK business time)
UK_SHOPPING_PERIODS = {
    "EARLY_MORNING": (0, 5),
    "MORNING": (6, 11),
    "AFTERNOON": (12, 16),
    "EVENING": (17, 20),
    "NIGHT": (21, 23),
}

DEFAULT_RANDOM_SEED = 20261126
BOOTSTRAP_REPLICATES = 2000
EVAL_TOP_KS = (3, 5, 10)
