"""Pre-evaluation zero-leakage verification across splits and Phases 3-6 training artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict

from .config import (
    DATA_PROCESSED_DIR,
    PHASE4_ARTIFACTS_DIR,
    PHASE5_ARTIFACTS_DIR,
    PHASE6_ARTIFACTS_DIR,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_pretest_leakage_audit() -> Dict[str, Any]:
    """
    Verify split boundaries and Phases 4-6 training metadata WITHOUT loading test item baskets
    for feature fitting or threshold tuning.
    """
    reports: Dict[str, Any] = {}

    for ds_id, folder in (
        ("basketiq_synthetic", "basketiq_synthetic_clean"),
        ("legacy_instacart", "legacy_instacart_clean"),
    ):
        pdir = DATA_PROCESSED_DIR / folder
        split_manifest = json.loads((pdir / "split_manifest.json").read_text(encoding="utf-8"))
        dq = json.loads((pdir / "data_quality_report.json").read_text(encoding="utf-8"))

        train_ids = set(split_manifest.get("train_transaction_ids", []))
        test_ids = set(split_manifest.get("test_transaction_ids", []))
        overlap = train_ids.intersection(test_ids)

        p4_meta = json.loads((PHASE4_ARTIFACTS_DIR / ds_id / "fp_growth" / "model_metadata.json").read_text(encoding="utf-8"))
        p5_meta = json.loads((PHASE5_ARTIFACTS_DIR / ds_id / "model_metadata.json").read_text(encoding="utf-8"))
        p6_meta = json.loads((PHASE6_ARTIFACTS_DIR / ds_id / "model_metadata.json").read_text(encoding="utf-8"))
        p5_profiles = json.loads((PHASE5_ARTIFACTS_DIR / ds_id / "customer_profiles.json").read_text(encoding="utf-8"))

        profile_tx_sum = sum(int(p.get("total_orders", 0)) for p in p5_profiles.get("profiles", []))

        split_hash_match = (
            p4_meta.get("training_split_hash") == split_manifest.get("training_split_hash")
            or p4_meta.get("training_split_hash") == p5_meta.get("training_split_hash")
        ) and p5_meta.get("training_split_hash") == p6_meta.get("training_split_hash")

        reports[ds_id] = {
            "split_strategy": split_manifest.get("split_strategy"),
            "train_count": len(train_ids),
            "test_count": len(test_ids),
            "clean_total": dq.get("clean_transaction_count"),
            "train_test_tx_id_overlap": len(overlap),
            "chronological_boundary": split_manifest.get("leakage_checks", dq.get("split_summary", {})),
            "phase4_train_tx_count": p4_meta.get("total_training_transactions"),
            "phase4_test_excluded": p4_meta.get("test_transactions_excluded"),
            "phase5_train_tx_count": p5_meta.get("total_training_transactions"),
            "phase5_profile_total_orders_sum": profile_tx_sum,
            "phase5_test_excluded": p5_meta.get("test_transactions_excluded"),
            "phase6_held_out_status": p6_meta.get("held_out_test_set_status"),
            "training_split_hash": p5_meta.get("training_split_hash"),
            "training_hash_consistent_across_phases": bool(split_hash_match),
            "passed": bool(
                len(overlap) == 0
                and len(train_ids) == p4_meta.get("total_training_transactions")
                and len(test_ids) == p4_meta.get("test_transactions_excluded")
                and profile_tx_sum == len(train_ids)
                and p6_meta.get("held_out_test_set_status") == "UNTOUCHED_STRICTLY_RESERVED_FOR_FINAL_PHASE_EVALUATION"
            ),
        }

    return {
        "audit_status": "PASSED" if all(v["passed"] for v in reports.values()) else "FAILED",
        "datasets": reports,
    }
