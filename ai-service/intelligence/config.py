"""Configuration, temporal period conventions, and validation allowlists for Phase 5."""

import re
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field, field_validator

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_PROCESSED_ROOT = ROOT_DIR / "data" / "processed"
DEFAULT_PHASE4_ARTIFACT_ROOT = ROOT_DIR / "data" / "artifacts" / "phase4"
DEFAULT_PHASE5_ARTIFACT_ROOT = ROOT_DIR / "data" / "artifacts" / "phase5"
DEFAULT_CATALOGUE_PATH = ROOT_DIR / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

PHASE5_SCHEMA_VERSION = "5.0.0"
TIMEZONE_POLICY = "Asia/Kolkata"

ALLOWED_DATASETS = {
    "basketiq_synthetic": "basketiq_synthetic_clean",
    "legacy_instacart": "legacy_instacart_clean",
}

SHOPPING_PERIODS = ("EARLY_MORNING", "MORNING", "AFTERNOON", "EVENING", "NIGHT")
VALID_CONTEXT_TYPES = {"period", "day_of_week", "weekend", "month", "quarter", "season"}
_SAFE_TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,62}$")


def validate_dataset_id(dataset_id: str) -> str:
    if not isinstance(dataset_id, str):
        raise ValueError("dataset_id must be a string")
    cleaned = dataset_id.strip().lower()
    if cleaned not in ALLOWED_DATASETS and not _SAFE_TOKEN_RE.match(cleaned):
        raise ValueError(f"Invalid dataset_id '{dataset_id}'.")
    if ".." in cleaned or "/" in cleaned or "\\" in cleaned:
        raise ValueError("Path traversal characters are not permitted in dataset_id")
    return cleaned


def map_hour_to_period(hour: Optional[int]) -> Optional[str]:
    """
    Inclusive hour-to-period mapping (Section 23):
      EARLY_MORNING: 00:00 - 05:59 (0..5)
      MORNING:       06:00 - 11:59 (6..11)
      AFTERNOON:     12:00 - 16:59 (12..16)
      EVENING:       17:00 - 20:59 (17..20)
      NIGHT:         21:00 - 23:59 (21..23)
    """
    if hour is None:
        return None
    h = int(hour)
    if not (0 <= h <= 23):
        raise ValueError(f"Invalid hour_of_day {hour}; expected 0..23")
    if h <= 5:
        return "EARLY_MORNING"
    if h <= 11:
        return "MORNING"
    if h <= 16:
        return "AFTERNOON"
    if h <= 20:
        return "EVENING"
    return "NIGHT"


def map_month_to_season(month: Optional[int]) -> Optional[str]:
    """
    Documented meteorological Indian season grouping (no festival assumptions encoded):
      WINTER:       Dec, Jan, Feb (12, 1, 2)
      SUMMER:       Mar, Apr, May (3, 4, 5)
      MONSOON:      Jun, Jul, Aug, Sep (6, 7, 8, 9)
      POST_MONSOON: Oct, Nov (10, 11)
    """
    if month is None:
        return None
    m = int(month)
    if m in (12, 1, 2):
        return "WINTER"
    if m in (3, 4, 5):
        return "SUMMER"
    if m in (6, 7, 8, 9):
        return "MONSOON"
    if m in (10, 11):
        return "POST_MONSOON"
    return None


class IntelligenceConfig(BaseModel):
    dataset_id: str = Field(default="basketiq_synthetic")
    split_name: str = Field(default="train")
    random_state: int = Field(default=42)
    kmeans_n_init: int = Field(default=20, ge=5, le=50)
    k_min: int = Field(default=2, ge=2, le=8)
    k_max: int = Field(default=8, ge=2, le=12)
    recency_half_life_days: float = Field(default=60.0, gt=1.0)
    min_segment_customers: int = Field(default=10, ge=2)
    min_context_transactions: int = Field(default=20, ge=1)
    min_product_context_count: int = Field(default=3, ge=1)
    min_rule_context_combined_count: int = Field(default=5, ge=1)
    established_min_orders: int = Field(default=5, ge=2)
    limited_min_orders: int = Field(default=1, ge=1)
    artifact_root: Optional[Path] = None

    @field_validator("dataset_id")
    @classmethod
    def _check_dataset(cls, v: str) -> str:
        return validate_dataset_id(v)

    @field_validator("split_name")
    @classmethod
    def _check_split(cls, v: str) -> str:
        if v.strip().lower() != "train":
            raise ValueError("Leakage policy requires split_name='train' for Phase 5 model fitting.")
        return "train"
