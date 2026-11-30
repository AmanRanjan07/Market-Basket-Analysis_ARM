"""
Atomic, Versioned JSON/CSV Artifact Serialization & Schema Validation for Phase 5.
Zero unsafe pickle; rejects path traversal and non-finite NaN/Infinity floats.
"""

import json
import os
from datetime import datetime, timezone
from importlib import metadata as pkg_meta
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from .config import ALLOWED_DATASETS, DEFAULT_PHASE5_ARTIFACT_ROOT, PHASE5_SCHEMA_VERSION, validate_dataset_id
from .loader import LoadedIntelligenceData


class Phase5ArtifactError(ValueError):
    """Raised on missing, invalid, or unsafe Phase 5 intelligence artifacts."""


def _safe_dataset_dir(dataset_id: str, artifact_root: Optional[Path] = None) -> Path:
    ds = validate_dataset_id(dataset_id)
    base = (artifact_root or DEFAULT_PHASE5_ARTIFACT_ROOT).resolve()
    resolved = (base / ds).resolve()
    try:
        resolved.relative_to(base)
    except ValueError as exc:
        raise Phase5ArtifactError("Path traversal outside Phase 5 artifact root forbidden") from exc
    return resolved


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(serialized, encoding="utf-8")
    os.replace(tmp, path)


def _atomic_write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    df.to_csv(tmp, index=False)
    os.replace(tmp, path)


def _dep_versions() -> Dict[str, str]:
    out: Dict[str, str] = {}
    for pkg in ("scikit-learn", "pandas", "numpy", "scipy", "mlxtend", "pydantic"):
        try:
            out[pkg] = pkg_meta.version(pkg)
        except pkg_meta.PackageNotFoundError:
            out[pkg] = "unavailable"
    return out


def save_phase5_artifacts(
    data: LoadedIntelligenceData,
    config: Any,
    profiles_payload: Dict[str, Any],
    rfm_payload: Dict[str, Any],
    clustering_payload: Dict[str, Any],
    rfm_vs_kmeans: Dict[str, Any],
    affinities_payload: Dict[str, Any],
    temporal_payload: Dict[str, Any],
    demo_profiles: List[Dict[str, Any]],
    coverage_report: Optional[Dict[str, Any]] = None,
    duration_sec: float = 0.0,
    artifact_root: Optional[Path] = None,
) -> Path:
    out_dir = _safe_dataset_dir(data.dataset_id, artifact_root or config.artifact_root)

    # Write individual modular artifacts cleanly
    _atomic_write_json(out_dir / "customer_profiles.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        **profiles_payload,
    })

    rfm_df = pd.DataFrame(rfm_payload.get("rfm_records", []))
    _atomic_write_csv(rfm_df, out_dir / "rfm_features.csv")
    _atomic_write_json(out_dir / "rfm_segments.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "rfm_capability": rfm_payload.get("rfm_capability"),
        "eligible_customers": rfm_payload.get("eligible_customers"),
        "distributions": rfm_payload.get("distributions"),
        "segment_summary": rfm_payload.get("segment_summary"),
        "rfm_vs_kmeans_comparison": rfm_vs_kmeans,
    })
    _atomic_write_json(out_dir / "rfm_scoring_boundaries.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        **(rfm_payload.get("scoring_boundaries") or {}),
    })

    feat_df = clustering_payload.get("features_df")
    if isinstance(feat_df, pd.DataFrame):
        _atomic_write_csv(feat_df, out_dir / "clustering_features.csv")

    _atomic_write_json(out_dir / "clustering_model.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        **(clustering_payload.get("model_artifact") or {"status": clustering_payload.get("status")}),
    })
    _atomic_write_json(out_dir / "cluster_assignments.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "selected_k": clustering_payload.get("selected_k"),
        "assignments": clustering_payload.get("assignments", []),
    })
    _atomic_write_json(out_dir / "cluster_profiles.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "selected_k": clustering_payload.get("selected_k"),
        "quality_caveat": clustering_payload.get("quality_caveat"),
        "cluster_profiles": clustering_payload.get("cluster_profiles", []),
    })
    _atomic_write_json(out_dir / "clustering_evaluation.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "selected_k": clustering_payload.get("selected_k"),
        "selection_metrics": clustering_payload.get("selection_metrics"),
        "reconstruction_parity_passed": clustering_payload.get("reconstruction_parity_passed"),
        "quality_caveat": clustering_payload.get("quality_caveat"),
        "evaluations": clustering_payload.get("evaluations", []),
    })

    _atomic_write_json(out_dir / "customer_product_affinity.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "recency_half_life_days": config.recency_half_life_days,
        "customers": affinities_payload.get("customer_product_affinity", {}),
        "global_product_popularity": affinities_payload.get("global_product_popularity", []),
    })
    _atomic_write_json(out_dir / "customer_category_affinity.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "customers": affinities_payload.get("customer_category_affinity", {}),
    })
    _atomic_write_json(out_dir / "segment_product_affinity.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        **(affinities_payload.get("segment_product_affinity") or {}),
    })

    _atomic_write_json(out_dir / "temporal_profiles.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        **temporal_payload.get("temporal_profiles", {}),
    })
    _atomic_write_json(out_dir / "temporal_product_affinity.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        **temporal_payload.get("temporal_product_affinity", {}),
    })
    _atomic_write_json(out_dir / "temporal_rule_contexts.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        **temporal_payload.get("temporal_rule_contexts", {}),
    })
    _atomic_write_json(out_dir / "demo_customer_profiles.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "is_synthetic": data.is_synthetic,
        "isolation_policy": "Synthetic demonstration scenarios strictly isolated from authenticated customer accounts.",
        "archetypes": demo_profiles,
    })

    if coverage_report is not None:
        _atomic_write_json(out_dir / "coverage_investigation.json", {
            "schema_version": PHASE5_SCHEMA_VERSION,
            **coverage_report,
        })

    artifact_sizes = {
        f.name: f.stat().st_size
        for f in sorted(out_dir.iterdir())
        if f.is_file()
    }

    _atomic_write_json(out_dir / "model_metadata.json", {
        "schema_version": PHASE5_SCHEMA_VERSION,
        "dataset_id": data.dataset_id,
        "provenance": data.provenance,
        "is_synthetic": data.is_synthetic,
        "has_calendar_dates": data.has_calendar_dates,
        "has_monetary": data.has_monetary,
        "rfm_capability": data.rfm_capability,
        "split_strategy": data.split_strategy,
        "training_cutoff_timestamp": data.training_cutoff_timestamp,
        "input_dataset_hash": data.input_dataset_hash,
        "training_split_hash": data.training_split_hash,
        "total_training_transactions": data.total_training_transactions,
        "total_training_customers": data.total_training_customers,
        "test_transactions_excluded": data.test_transactions_excluded,
        "selected_kmeans_k": clustering_payload.get("selected_k"),
        "rfm_segment_count": len(rfm_payload.get("segment_summary", [])),
        "random_state": config.random_state,
        "kmeans_n_init": config.kmeans_n_init,
        "recency_half_life_days": config.recency_half_life_days,
        "processing_duration_sec": round(duration_sec, 4),
        "artifact_sizes_bytes": artifact_sizes,
        "missing_feature_limitations": (
            [] if data.rfm_capability == "FULL_RFM"
            else ["Calendar dates and monetary values unavailable in legacy source dataset; RF/behavioural mode applied."]
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dependency_versions": _dep_versions(),
    })

    return out_dir


def load_phase5_artifact(
    dataset_id: str,
    filename: str,
    artifact_root: Optional[Path] = None,
) -> Dict[str, Any]:
    if "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".json"):
        raise Phase5ArtifactError("Invalid Phase 5 artifact filename")
    ds_dir = _safe_dataset_dir(dataset_id, artifact_root)
    target = ds_dir / filename
    if not target.exists():
        raise FileNotFoundError(f"Phase 5 artifact not found: {filename}")
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise Phase5ArtifactError(f"Corrupted JSON artifact {filename}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != PHASE5_SCHEMA_VERSION:
        raise Phase5ArtifactError(f"Invalid or incompatible schema_version in {filename}")
    return data


def list_phase5_datasets(artifact_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    base = (artifact_root or DEFAULT_PHASE5_ARTIFACT_ROOT).resolve()
    out = []
    for ds_id in sorted(ALLOWED_DATASETS.keys()):
        meta_path = base / ds_id / "model_metadata.json"
        if meta_path.exists():
            try:
                m = json.loads(meta_path.read_text(encoding="utf-8"))
                out.append({
                    "dataset_id": ds_id,
                    "is_synthetic": m.get("is_synthetic"),
                    "rfm_capability": m.get("rfm_capability"),
                    "total_training_customers": m.get("total_training_customers"),
                    "total_training_transactions": m.get("total_training_transactions"),
                    "selected_kmeans_k": m.get("selected_kmeans_k"),
                    "generated_at": m.get("generated_at"),
                })
            except Exception:
                pass
    return out
