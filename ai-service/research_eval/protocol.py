"""Freezes the Phase 9 experimental protocol and verifies pre-test SHA-256 hashes BEFORE test access."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from enhanced_mba.artifacts import _atomic_write_json
from enhanced_mba.config import WEIGHT_PROFILES

from .config import (
    BOOTSTRAP_REPLICATES,
    BOOTSTRAP_SEED,
    EVAL_TOP_KS,
    EXPERIMENT_ID,
    PHASE4_ARTIFACTS_DIR,
    PHASE5_ARTIFACTS_DIR,
    PHASE6_ARTIFACTS_DIR,
    PHASE9_ARTIFACTS_DIR,
    PROTOCOL_VERSION,
)
from .leakage_audit import run_pretest_leakage_audit, sha256_file


def freeze_experimental_protocol() -> Dict[str, Any]:
    """
    Audit pre-test leakage, snapshot SHA-256 hashes of all training artifacts and frozen
    scoring/evaluation parameters, and persist `frozen_experimental_protocol.json` prior
    to evaluating any final held-out test transaction.
    """
    audit = run_pretest_leakage_audit()
    if audit["audit_status"] != "PASSED":
        raise RuntimeError(f"Pre-test leakage audit failed; cannot freeze protocol: {audit}")

    tracked_files = {
        "basketiq_synthetic_phase4_rules_0.01": PHASE4_ARTIFACTS_DIR / "basketiq_synthetic" / "fp_growth" / "association_rules.json",
        "basketiq_synthetic_phase5_metadata": PHASE5_ARTIFACTS_DIR / "basketiq_synthetic" / "model_metadata.json",
        "basketiq_synthetic_phase6_config": PHASE6_ARTIFACTS_DIR / "basketiq_synthetic" / "scoring_config.json",
        "basketiq_synthetic_phase6_norm": PHASE6_ARTIFACTS_DIR / "basketiq_synthetic" / "normalization_parameters.json",
        "basketiq_synthetic_phase6_validation": PHASE6_ARTIFACTS_DIR / "basketiq_synthetic" / "validation_results.json",
        "legacy_instacart_phase4_rules_0.05": PHASE4_ARTIFACTS_DIR / "legacy_instacart" / "fp_growth" / "association_rules.json",
        "legacy_instacart_phase5_metadata": PHASE5_ARTIFACTS_DIR / "legacy_instacart" / "model_metadata.json",
        "legacy_instacart_phase6_config": PHASE6_ARTIFACTS_DIR / "legacy_instacart" / "scoring_config.json",
    }

    artifact_hashes = {
        key: sha256_file(path) for key, path in tracked_files.items() if path.exists()
    }

    scoring_cfg = json.loads((PHASE6_ARTIFACTS_DIR / "basketiq_synthetic" / "scoring_config.json").read_text(encoding="utf-8"))

    protocol: Dict[str, Any] = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "FROZEN_BEFORE_HELD_OUT_TEST_ACCESS",
        "pretest_leakage_audit": audit,
        "dataset_splits": {
            "basketiq_synthetic": {
                "train_transactions": 7620,
                "held_out_test_transactions": 1905,
                "split_strategy": "CHRONOLOGICAL_TIMESTAMP_SPLIT",
                "is_synthetic": True,
            },
            "legacy_instacart": {
                "train_transactions": 225,
                "held_out_test_transactions": 75,
                "split_strategy": "PER_CUSTOMER_LATEST_ORDER_SEQUENCE",
                "is_synthetic": True,
                "caveat": "No calendar dates or monetary prices/costs; exploratory small-sample benchmark (n=75).",
            },
        },
        "inclusion_criteria": {
            "eligible_basket_min_distinct_items": 2,
            "singleton_baskets_handling": "Explicitly counted and excluded from masked target completion.",
            "masking_strategy": "Deterministic cyclic single-item holdout (held_idx = eval_idx % len(sorted_distinct_items)) across sorted transactions.",
            "candidate_pool_rule": "Traditional and Enhanced MBA share identical eligible rule-derived candidate pools per support threshold.",
            "customer_history_cutoff": "Only training split features/profiles; cold-start customers fall back strictly to NO_HISTORY without future test leakage.",
        },
        "frozen_thresholds_and_configs": {
            "basketiq_synthetic_supports": [0.01, 0.005],
            "legacy_instacart_supports": [0.05],
            "min_confidence": 0.20,
            "min_lift": 1.0,
            "k_values": list(EVAL_TOP_KS),
            "weight_profiles": {k: v.as_dict() for k, v in WEIGHT_PROFILES.items()},
            "hyperparameters": scoring_cfg.get("hyperparameters", {}),
        },
        "statistical_protocol": {
            "seed": BOOTSTRAP_SEED,
            "bootstrap_replicates": BOOTSTRAP_REPLICATES,
            "resampling_unit": "canonical_customer_id cluster bootstrap + paired customer sign-flip permutation test",
            "alpha": 0.05,
        },
        "artifact_sha256_hashes": artifact_hashes,
    }

    cfg_canonical = json.dumps(
        {
            "thresholds": protocol["frozen_thresholds_and_configs"],
            "inclusion": protocol["inclusion_criteria"],
            "stats": protocol["statistical_protocol"],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    protocol["frozen_configuration_hash"] = hashlib.sha256(cfg_canonical.encode("utf-8")).hexdigest()

    out_path = PHASE9_ARTIFACTS_DIR / "frozen_experimental_protocol.json"
    _atomic_write_json(out_path, protocol)
    return protocol
