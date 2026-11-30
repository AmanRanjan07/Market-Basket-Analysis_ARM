"""
Versioned, Atomic JSON Artifact Serialization & Strict Schema Validation for Phase 4.
Zero unsafe pickle deserialization; rejects NaN/Infinity and path traversal attempts.
"""

import json
import os
from datetime import datetime, timezone
from importlib import metadata as pkg_meta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .config import (
    ALLOWED_ALGORITHMS,
    ALLOWED_DATASETS,
    DEFAULT_ARTIFACT_ROOT,
    MiningConfig,
    validate_algorithm_name,
    validate_dataset_id,
)
from .metrics import is_valid_finite_number
from .transaction_loader import LoadedTransactions

PHASE4_SCHEMA_VERSION = "4.0.0"


class ArtifactValidationError(ValueError):
    """Raised when a Phase 4 artifact fails integrity, numeric, or schema validation."""


def _atomic_write_json(target_path: Path, payload: Any) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    # allow_nan=False prevents invalid JSON Inf / NaN leakage permanently
    serialized = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    tmp_path.write_text(serialized, encoding="utf-8")
    os.replace(tmp_path, target_path)


def _safe_resolve_artifact_dir(
    dataset_id: str,
    algorithm: Optional[str] = None,
    artifact_root: Optional[Path] = None,
) -> Path:
    ds = validate_dataset_id(dataset_id)
    base = (artifact_root or DEFAULT_ARTIFACT_ROOT).resolve()
    target = (base / ds / validate_algorithm_name(algorithm)) if algorithm else (base / ds)
    resolved = target.resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise ArtifactValidationError("Path traversal outside artifact root is forbidden") from exc
    return resolved


def _dependency_versions() -> Dict[str, str]:
    versions: Dict[str, str] = {}
    for pkg in ("mlxtend", "pandas", "numpy", "scipy", "scikit-learn", "pydantic"):
        try:
            versions[pkg] = pkg_meta.version(pkg)
        except pkg_meta.PackageNotFoundError:
            versions[pkg] = "unavailable"
    return versions


def save_mining_artifacts(
    loaded: LoadedTransactions,
    config: MiningConfig,
    itemsets: List[Dict[str, Any]],
    rules: List[Dict[str, Any]],
    rule_stats: Dict[str, Any],
    algo_diagnostics: Dict[str, Any],
    artifact_root: Optional[Path] = None,
) -> Path:
    out_dir = _safe_resolve_artifact_dir(config.dataset_id, config.algorithm, artifact_root or config.artifact_root)

    # Validate finite metrics before writing
    for r in rules:
        for req in ("support", "confidence", "lift", "leverage"):
            val = r.get(req)
            if val is not None and not is_valid_finite_number(val):
                raise ArtifactValidationError(f"Non-finite metric '{req}' in rule {r.get('rule_id')}")
        conv = r.get("conviction")
        if conv is not None and not is_valid_finite_number(conv):
            raise ArtifactValidationError(f"Non-finite conviction in rule {r.get('rule_id')}")

    by_length: Dict[str, int] = {}
    for it in itemsets:
        k = str(it["length"])
        by_length[k] = by_length.get(k, 0) + 1

    metadata_payload = {
        "schema_version": PHASE4_SCHEMA_VERSION,
        "dataset_id": config.dataset_id,
        "provenance": loaded.provenance,
        "is_synthetic": bool(loaded.provenance.get("is_synthetic", True)),
        "split_name": loaded.split_name,
        "split_strategy": loaded.split_strategy,
        "leakage_verified": loaded.leakage_verified,
        "input_dataset_hash": loaded.input_dataset_hash,
        "training_split_hash": loaded.training_split_hash,
        "algorithm": config.algorithm,
        "implementation": algo_diagnostics.get("implementation", config.algorithm),
        "min_support": config.min_support,
        "effective_min_support": algo_diagnostics.get("effective_min_support", config.min_support),
        "effective_min_count": algo_diagnostics.get("effective_min_count", 1),
        "min_confidence": config.min_confidence,
        "min_lift": config.min_lift,
        "max_itemset_length": config.max_itemset_length,
        "max_antecedent_length": config.max_antecedent_length,
        "max_consequent_length": config.max_consequent_length,
        "total_training_transactions": loaded.total_transactions,
        "test_transactions_excluded": loaded.test_transactions_excluded,
        "distinct_products": loaded.distinct_products,
        "single_item_baskets": loaded.single_item_baskets,
        "multi_item_baskets": loaded.multi_item_baskets,
        "avg_basket_size": loaded.avg_basket_size,
        "frequent_itemset_count": len(itemsets),
        "frequent_itemsets_by_length": by_length,
        "rule_count": len(rules),
        "total_rules_before_cap": rule_stats.get("total_rules_before_cap", len(rules)),
        "rules_truncated": bool(rule_stats.get("rules_truncated", False) or algo_diagnostics.get("truncated", False)),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dependency_versions": _dependency_versions(),
    }

    _atomic_write_json(out_dir / "frequent_itemsets.json", {
        "schema_version": PHASE4_SCHEMA_VERSION,
        "dataset_id": config.dataset_id,
        "algorithm": config.algorithm,
        "total_training_transactions": loaded.total_transactions,
        "itemsets": itemsets,
    })
    _atomic_write_json(out_dir / "association_rules.json", {
        "schema_version": PHASE4_SCHEMA_VERSION,
        "dataset_id": config.dataset_id,
        "algorithm": config.algorithm,
        "total_training_transactions": loaded.total_transactions,
        "rules": rules,
    })
    _atomic_write_json(out_dir / "model_metadata.json", metadata_payload)
    return out_dir


def save_comparison_artifact(dataset_id: str, comparison_payload: Dict[str, Any], artifact_root: Optional[Path] = None) -> Path:
    ds_dir = _safe_resolve_artifact_dir(dataset_id, None, artifact_root)
    target = ds_dir / "algorithm_comparison.json"
    _atomic_write_json(target, {"schema_version": PHASE4_SCHEMA_VERSION, **comparison_payload})
    return target


def save_threshold_analysis_artifact(dataset_id: str, sensitivity_payload: Dict[str, Any], artifact_root: Optional[Path] = None) -> Path:
    ds_dir = _safe_resolve_artifact_dir(dataset_id, None, artifact_root)
    target = ds_dir / "threshold_analysis.json"
    _atomic_write_json(target, {"schema_version": PHASE4_SCHEMA_VERSION, **sensitivity_payload})
    return target


def load_mining_artifacts(
    dataset_id: str,
    algorithm: str = "fp_growth",
    artifact_root: Optional[Path] = None,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Load and validate Phase 4 metadata, itemsets, and association rules safely."""
    out_dir = _safe_resolve_artifact_dir(dataset_id, algorithm, artifact_root)
    meta_path = out_dir / "model_metadata.json"
    itemsets_path = out_dir / "frequent_itemsets.json"
    rules_path = out_dir / "association_rules.json"

    for req in (meta_path, itemsets_path, rules_path):
        if not req.exists():
            raise FileNotFoundError(f"Phase 4 artifact missing: {req.name}")

    try:
        metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        itemset_doc = json.loads(itemsets_path.read_text(encoding="utf-8"))
        rules_doc = json.loads(rules_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ArtifactValidationError(f"Corrupted JSON artifact: {exc}") from exc

    required_meta = {
        "schema_version",
        "dataset_id",
        "algorithm",
        "total_training_transactions",
        "training_split_hash",
        "rule_count",
        "frequent_itemset_count",
    }
    if not isinstance(metadata, dict) or not required_meta.issubset(metadata.keys()):
        raise ArtifactValidationError("model_metadata.json missing required schema fields")
    if metadata.get("schema_version") != PHASE4_SCHEMA_VERSION:
        raise ArtifactValidationError(f"Unsupported schema_version: {metadata.get('schema_version')}")

    rules = rules_doc.get("rules")
    itemsets = itemset_doc.get("itemsets")
    if not isinstance(rules, list) or not isinstance(itemsets, list):
        raise ArtifactValidationError("Artifacts must contain 'rules' and 'itemsets' lists")

    for r in rules:
        if not isinstance(r, dict) or "antecedent" not in r or "consequent" not in r:
            raise ArtifactValidationError("Malformed rule object in association_rules.json")
        for num_field in ("support", "confidence", "lift", "leverage"):
            val = r.get(num_field)
            if val is not None and not is_valid_finite_number(val):
                raise ArtifactValidationError(f"Invalid non-finite numeric metric '{num_field}' in rule")

    return metadata, itemsets, rules


def list_available_datasets(artifact_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    base = (artifact_root or DEFAULT_ARTIFACT_ROOT).resolve()
    available = []
    for ds_id in sorted(ALLOWED_DATASETS.keys()):
        algos = []
        for algo in ALLOWED_ALGORITHMS:
            meta_file = base / ds_id / algo / "model_metadata.json"
            if meta_file.exists():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    algos.append({
                        "algorithm": algo,
                        "frequent_itemset_count": meta.get("frequent_itemset_count", 0),
                        "rule_count": meta.get("rule_count", 0),
                        "total_training_transactions": meta.get("total_training_transactions", 0),
                        "generated_at": meta.get("generated_at"),
                    })
                except Exception:
                    pass
        available.append({
            "dataset_id": ds_id,
            "algorithms_ready": algos,
        })
    return available
