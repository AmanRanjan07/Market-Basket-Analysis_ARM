"""Validated mining configurations and allowlists for BasketIQ Phase 4."""

import re
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field, field_validator, model_validator

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_PROCESSED_ROOT = ROOT_DIR / "data" / "processed"
DEFAULT_ARTIFACT_ROOT = ROOT_DIR / "data" / "artifacts" / "phase4"
DEFAULT_CATALOGUE_PATH = ROOT_DIR / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

ALLOWED_ALGORITHMS = ("fp_growth", "eclat")

ALLOWED_DATASETS = {
    "basketiq_synthetic": "basketiq_synthetic_clean",
    "legacy_instacart": "legacy_instacart_clean",
}

_SAFE_TOKEN_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,62}$")


def validate_dataset_id(dataset_id: str) -> str:
    if not isinstance(dataset_id, str):
        raise ValueError("dataset_id must be a string")
    cleaned = dataset_id.strip().lower()
    if cleaned not in ALLOWED_DATASETS and not _SAFE_TOKEN_RE.match(cleaned):
        raise ValueError(f"Invalid dataset_id '{dataset_id}'. Expected allowlisted safe identifier.")
    if ".." in cleaned or "/" in cleaned or "\\" in cleaned:
        raise ValueError("Path traversal characters are not permitted in dataset_id")
    return cleaned


def validate_algorithm_name(algorithm: str) -> str:
    if not isinstance(algorithm, str):
        raise ValueError("algorithm must be a string")
    cleaned = algorithm.strip().lower()
    if cleaned not in ALLOWED_ALGORITHMS:
        raise ValueError(f"Unsupported algorithm '{algorithm}'. Allowed: {ALLOWED_ALGORITHMS}")
    return cleaned


class MiningConfig(BaseModel):
    algorithm: str = Field(default="fp_growth")
    min_support: float = Field(default=0.01, gt=0.0, le=1.0)
    min_support_count: Optional[int] = Field(default=None, ge=1)
    min_confidence: float = Field(default=0.20, ge=0.0, le=1.0)
    min_lift: float = Field(default=1.0, ge=0.0)
    max_itemset_length: int = Field(default=3, ge=1, le=10)
    max_antecedent_length: int = Field(default=2, ge=1, le=9)
    max_consequent_length: int = Field(default=1, ge=1, le=5)
    max_rules: Optional[int] = Field(default=5000, ge=1, le=100000)
    max_candidates: int = Field(default=250000, ge=100, le=2000000)
    dataset_id: str = Field(default="basketiq_synthetic")
    split_name: str = Field(default="train")
    artifact_root: Optional[Path] = None

    @field_validator("algorithm")
    @classmethod
    def _check_algo(cls, v: str) -> str:
        return validate_algorithm_name(v)

    @field_validator("dataset_id")
    @classmethod
    def _check_dataset(cls, v: str) -> str:
        return validate_dataset_id(v)

    @field_validator("split_name")
    @classmethod
    def _check_split(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if cleaned != "train":
            raise ValueError("Leakage prevention policy permits mining ONLY on 'train' split.")
        return cleaned

    @model_validator(mode="after")
    def _check_lengths(self) -> "MiningConfig":
        if self.max_antecedent_length + self.max_consequent_length > self.max_itemset_length:
            # Clamp cleanly only if default overshoots, else raise explicit config error
            if self.max_antecedent_length >= self.max_itemset_length:
                raise ValueError(
                    "max_antecedent_length must be strictly less than max_itemset_length "
                    "to leave at least 1 consequent item (or raise max_itemset_length)."
                )
        return self

    def effective_min_support(self, total_transactions: int) -> float:
        if total_transactions <= 0:
            return self.min_support
        if self.min_support_count is not None:
            return max(self.min_support, self.min_support_count / float(total_transactions))
        return self.min_support

    def effective_min_count(self, total_transactions: int) -> int:
        if total_transactions <= 0:
            return 1
        supp = self.effective_min_support(total_transactions)
        # Small epsilon guards IEEE-754 products like 0.6 * 5 = 3.0000000000000004
        import math
        count = math.ceil((supp * total_transactions) - 1e-12)
        if self.min_support_count is not None:
            count = max(count, self.min_support_count)
        return max(1, count)
