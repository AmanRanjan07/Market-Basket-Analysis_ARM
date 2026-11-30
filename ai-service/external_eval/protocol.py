"""Freeze Phase 9.1 external UCI Online Retail II experimental protocol & verify zero leakage BEFORE test access."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict

from enhanced_mba.config import WEIGHT_PROFILES

from .config import (
    BOOTSTRAP_REPLICATES,
    DATA_PROCESSED_DIR,
    DATASET_ID,
    DEFAULT_RANDOM_SEED,
    EVAL_TOP_KS,
    EXPERIMENT_ID,
    PHASE9_EXT_DIR,
    PROTOCOL_VERSION,
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_uci_leakage_audit() -> Dict[str, Any]:
    split_path = DATA_PROCESSED_DIR / "split_manifest.json"
    dq_path = DATA_PROCESSED_DIR / "data_quality_report.json"
    clean_csv = DATA_PROCESSED_DIR / "cleaned_transactions.csv"

    split_doc = json.loads(split_path.read_text(encoding="utf-8"))
    dq_doc = json.loads(dq_path.read_text(encoding="utf-8"))

    train_ids = set(split_doc["train_transaction_ids"])
    sub_train_ids = set(split_doc["sub_train_transaction_ids"])
    sub_val_ids = set(split_doc["sub_val_transaction_ids"])
    test_ids = set(split_doc["test_transaction_ids"])

    overlap_train_test = len(train_ids & test_ids)
    overlap_sub = len(sub_train_ids & sub_val_ids)
    chronology_ok = str(split_doc["train_max_timestamp"]) <= str(split_doc["test_min_timestamp"])

    passed = (
        overlap_train_test == 0
        and overlap_sub == 0
        and chronology_ok
        and len(train_ids) == split_doc["train_transactions"]
        and len(test_ids) == split_doc["test_transactions"]
    )

    return {
        "audit_status": "PASSED" if passed else "FAILED",
        "dataset_id": DATASET_ID,
        "split_strategy": split_doc["split_strategy"],
        "train_transactions": len(train_ids),
        "sub_train_transactions": len(sub_train_ids),
        "sub_val_transactions": len(sub_val_ids),
        "test_transactions": len(test_ids),
        "train_test_tx_id_overlap": overlap_train_test,
        "sub_train_sub_val_tx_overlap": overlap_sub,
        "train_max_timestamp": split_doc["train_max_timestamp"],
        "test_min_timestamp": split_doc["test_min_timestamp"],
        "chronology_respected": chronology_ok,
        "training_split_hash": split_doc["training_split_hash"],
        "test_split_hash": split_doc["test_split_hash"],
        "cleaned_transactions_sha256": _sha256_file(clean_csv),
        "raw_workbook_sha256": dq_doc["raw_counts"]["raw_workbook_sha256"],
    }


def freeze_uci_protocol() -> Dict[str, Any]:
    PHASE9_EXT_DIR.mkdir(parents=True, exist_ok=True)
    audit = run_uci_leakage_audit()
    if audit["audit_status"] != "PASSED":
        raise RuntimeError(f"UCI pre-test leakage audit failed: {audit}")

    # Effective profiles for UCI where Profitability (P) is strictly UNAVAILABLE
    active_profiles = {
        k: {
            "weights_nominal": WEIGHT_PROFILES[k].as_dict(),
            "profitability_status": "UNAVAILABLE (no genuine wholesale cost data in UCI Online Retail II -> weight P omitted & remaining weights renormalized proportionally)",
        }
        for k in ("balanced", "relevance_oriented", "discovery_oriented")
    }

    protocol: Dict[str, Any] = {
        "schema_version": PROTOCOL_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "dataset_id": DATASET_ID,
        "frozen_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "FROZEN_BEFORE_HELD_OUT_TEST_ACCESS",
        "pretest_leakage_audit": audit,
        "data_split_policy": {
            "train_ratio": 0.80,
            "sub_train_ratio_of_total": 0.64,
            "sub_val_ratio_of_total": 0.16,
            "held_out_test_ratio": 0.20,
            "granularity": "Complete chronological UK invoice (never splitting items inside an invoice across splits).",
        },
        "inclusion_and_masking": {
            "eligible_held_out_min_distinct_skus": 2,
            "singleton_invoices": "Explicitly counted and excluded from masked target completion denominator.",
            "masking_rule": "Deterministic cyclic single-item holdout (held_idx = eval_idx % len(sorted_distinct_items)).",
            "guest_invoices_without_customer_id": "Eligible for non-personalized association mining & evaluation (Customer Relevance R marked UNAVAILABLE and renormalized across [A, S, N, T]); strictly excluded from RFM & clustering.",
        },
        "mining_thresholds": {
            "primary_min_supports": [0.02, 0.015],
            "sensitivity_supports": [0.05, 0.03, 0.02, 0.015],
            "min_confidence": 0.20,
            "min_lift": 1.0,
            "max_itemset_length": 3,
            "algorithms": ["fp_growth", "eclat"],
        },
        "bvs_and_missing_components": {
            "evaluated_variants": [
                "popularity_baseline",
                "traditional_0.02",
                "enhanced_balanced_0.02",
                "association_plus_stability_0.02",
                "traditional_0.015",
                "enhanced_balanced_0.015",
                "enhanced_relevance_0.015",
                "enhanced_discovery_0.015",
                "association_plus_stability_0.015",
            ],
            "active_weight_profiles": active_profiles,
            "profitability_policy": "UNAVAILABLE — never synthesized or fabricated; business_oriented margin profile omitted as non-meaningful without costs.",
            "category_policy": "UNAVAILABLE — original UCI dataset has no category column; category affinity omitted.",
            "timezone_policy": "UK retailer naive local timestamps preserved (Europe/London business context, not Asia/Kolkata).",
        },
        "metrics_and_statistics": {
            "top_ks": list(EVAL_TOP_KS),
            "ranking_metrics": ["Precision@K", "Recall@K", "HitRate@K", "NDCG@K", "MRR"],
            "catalog_metrics": ["Availability", "SKU_Coverage", "Novelty", "Stability", "Customer_Relevance", "Temporal_Relevance"],
            "statistical_inference": {
                "method": "Customer-Cluster Paired Bootstrap (guest invoices clustered by invoice ID when customer ID is missing)",
                "replicates": BOOTSTRAP_REPLICATES,
                "random_seed": DEFAULT_RANDOM_SEED,
            },
        },
    }
    canon = json.dumps(protocol, sort_keys=True, separators=(",", ":")).encode("utf-8")
    protocol["frozen_configuration_hash"] = hashlib.sha256(canon).hexdigest()

    (PHASE9_EXT_DIR / "frozen_experimental_protocol.json").write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    (PHASE9_EXT_DIR / "uci_data_leakage_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
    return protocol


if __name__ == "__main__":
    p = freeze_uci_protocol()
    print(json.dumps({
        "status": p["status"],
        "frozen_configuration_hash": p["frozen_configuration_hash"],
        "train_transactions": p["pretest_leakage_audit"]["train_transactions"],
        "test_transactions": p["pretest_leakage_audit"]["test_transactions"],
        "audit_status": p["pretest_leakage_audit"]["audit_status"],
    }, indent=2))
