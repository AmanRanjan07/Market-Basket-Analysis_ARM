"""
Versioned, Atomic JSON Artifact Serialization & Validation for Phase 6 Enhanced MBA.
Zero unsafe pickle deserialization; enforces schema_version="6.0.0", finite JSON floats
(allow_nan=False), path-traversal guards, and explicit dataset provenance.
"""

import json
import os
from datetime import datetime, timezone
from importlib import metadata as pkg_meta
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import DEFAULT_PHASE6_ARTIFACT_ROOT, PHASE6_SCHEMA_VERSION, WEIGHT_PROFILES

ALLOWED_DATASETS = {"basketiq_synthetic", "legacy_instacart"}


class Phase6ArtifactError(ValueError):
    """Raised on invalid, missing, or unsafe Phase 6 artifacts."""


def validate_dataset_id(dataset_id: str) -> str:
    ds = (dataset_id or "basketiq_synthetic").strip().lower()
    if ds not in ALLOWED_DATASETS:
        raise Phase6ArtifactError(f"Unsupported dataset_id '{dataset_id}'. Allowed: {sorted(ALLOWED_DATASETS)}")
    return ds


def _safe_dataset_dir(dataset_id: str, artifact_root: Optional[Path] = None) -> Path:
    ds = validate_dataset_id(dataset_id)
    base = (artifact_root or DEFAULT_PHASE6_ARTIFACT_ROOT).resolve()
    resolved = (base / ds).resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise Phase6ArtifactError("Path traversal outside Phase 6 artifact root forbidden") from exc
    return resolved


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(serialized, encoding="utf-8")
    os.replace(tmp, path)


def _dep_versions() -> Dict[str, str]:
    versions: Dict[str, str] = {}
    for pkg in ("scikit-learn", "pandas", "numpy", "scipy", "mlxtend", "pydantic", "fastapi"):
        try:
            versions[pkg] = pkg_meta.version(pkg)
        except pkg_meta.PackageNotFoundError:
            versions[pkg] = "unavailable"
    return versions


def save_phase6_artifacts(
    dataset_id: str,
    provenance_meta: Dict[str, Any],
    scoring_config_payload: Dict[str, Any],
    normalization_payload: Dict[str, Any],
    association_strength_payload: Dict[str, Any],
    profitability_payload: Dict[str, Any],
    stability_payload: Dict[str, Any],
    novelty_payload: Dict[str, Any],
    temporal_metadata_payload: Dict[str, Any],
    component_availability_payload: Dict[str, Any],
    validation_payload: Dict[str, Any],
    ablation_payload: Dict[str, Any],
    sensitivity_payload: Dict[str, Any],
    fixture_results: Dict[str, Any],
    latency_benchmarks: Optional[Dict[str, Any]] = None,
    duration_sec: float = 0.0,
    artifact_root: Optional[Path] = None,
) -> Path:
    out_dir = _safe_dataset_dir(dataset_id, artifact_root)

    _atomic_write_json(out_dir / "scoring_config.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **scoring_config_payload,
    })
    _atomic_write_json(out_dir / "normalization_parameters.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **normalization_payload,
    })
    _atomic_write_json(out_dir / "association_strength.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **association_strength_payload,
    })
    _atomic_write_json(out_dir / "profitability_features.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **profitability_payload,
    })
    _atomic_write_json(out_dir / "rule_stability.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **stability_payload,
    })
    _atomic_write_json(out_dir / "product_novelty.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **novelty_payload,
    })
    _atomic_write_json(out_dir / "temporal_relevance_metadata.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **temporal_metadata_payload,
    })
    _atomic_write_json(out_dir / "component_availability.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **component_availability_payload,
    })
    _atomic_write_json(out_dir / "validation_results.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **validation_payload,
    })
    _atomic_write_json(out_dir / "ablation_results.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **ablation_payload,
    })
    _atomic_write_json(out_dir / "weight_sensitivity_results.json", {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "dataset_id": dataset_id,
        **sensitivity_payload,
    })

    model_metadata = {
        "schema_version": PHASE6_SCHEMA_VERSION,
        "phase": "Phase 6 — Enhanced Market Basket Analysis & Composite Business Value Score (BVS)",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "generation_duration_sec": round(float(duration_sec), 4),
        "dataset_id": dataset_id,
        **provenance_meta,
        "held_out_test_set_status": "UNTOUCHED_STRICTLY_RESERVED_FOR_FINAL_PHASE_EVALUATION",
        "weight_profiles": {k: v.as_dict() for k, v in WEIGHT_PROFILES.items()},
        "fixture_verification": fixture_results,
        "latency_benchmarks": latency_benchmarks or {},
        "dependency_versions": _dep_versions(),
        "artifact_files": [
            "scoring_config.json",
            "normalization_parameters.json",
            "association_strength.json",
            "profitability_features.json",
            "rule_stability.json",
            "product_novelty.json",
            "temporal_relevance_metadata.json",
            "component_availability.json",
            "validation_results.json",
            "ablation_results.json",
            "weight_sensitivity_results.json",
            "model_metadata.json",
        ],
    }
    _atomic_write_json(out_dir / "model_metadata.json", model_metadata)
    return out_dir


def load_phase6_artifact(
    dataset_id: str,
    filename: str,
    artifact_root: Optional[Path] = None,
) -> Dict[str, Any]:
    out_dir = _safe_dataset_dir(dataset_id, artifact_root)
    if not filename or "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".json"):
        raise Phase6ArtifactError(f"Invalid Phase 6 artifact filename: {filename}")
    target = (out_dir / filename).resolve()
    try:
        target.relative_to(out_dir)
    except ValueError as exc:
        raise Phase6ArtifactError("Path traversal inside Phase 6 artifact filename forbidden") from exc
    if not target.exists():
        raise FileNotFoundError(f"Missing Phase 6 artifact: {target}")
    payload = json.loads(target.read_text(encoding="utf-8"))
    if payload.get("schema_version") != PHASE6_SCHEMA_VERSION:
        raise Phase6ArtifactError(f"Incompatible schema version in {filename}: {payload.get('schema_version')}")
    return payload
