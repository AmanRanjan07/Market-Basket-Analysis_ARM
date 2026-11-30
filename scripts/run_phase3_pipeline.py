#!/usr/bin/env python3
"""
Executes the reproducible Phase 3 data engineering pipeline:
  1. Preprocesses preserved Legacy Dataset A (ai-service/dataset/) -> data/processed/legacy_instacart_clean/
  2. Generates BasketIQ Synthetic Dataset C (1,000 customers, 10,000 transactions, seed=42) -> data/processed/basketiq_synthetic/
  3. Preprocesses Dataset C -> data/processed/basketiq_synthetic_clean/
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai-service"))

from pipeline.synthetic_generator import generate_synthetic_dataset, load_basketiq_catalogue
from pipeline.preprocessing import preprocess_instacart_dataset, preprocess_canonical_csv_dataset


def main() -> None:
    catalogue = load_basketiq_catalogue()

    legacy_report = preprocess_instacart_dataset(
        input_dir=ROOT / "ai-service" / "dataset",
        output_dir=ROOT / "data" / "processed" / "legacy_instacart_clean",
        source_dataset="instacart_legacy",
        basketiq_catalogue=catalogue,
    )

    syn_raw_dir = ROOT / "data" / "processed" / "basketiq_synthetic"
    syn_manifest = generate_synthetic_dataset(
        output_dir=syn_raw_dir,
        num_customers=1000,
        num_transactions=10000,
        months=12,
        seed=42,
    )

    syn_report = preprocess_canonical_csv_dataset(
        input_dir=syn_raw_dir,
        output_dir=ROOT / "data" / "processed" / "basketiq_synthetic_clean",
        source_dataset="basketiq_synthetic",
        basketiq_catalogue=catalogue,
    )

    summary = {
        "legacy_dataset_a": legacy_report,
        "synthetic_dataset_c_manifest": syn_manifest["parameters"],
        "synthetic_dataset_c_report": syn_report,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
