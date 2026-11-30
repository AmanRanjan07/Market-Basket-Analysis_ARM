#!/usr/bin/env python3
"""
BasketIQ Dataset Verification and Local Ingestion CLI.

Supported datasets:
  - Dataset A (legacy_instacart_demo): ai-service/dataset/ (preserved unmodified)
  - Dataset B (research_public): optional local Kaggle Instacart CSVs placed in data/raw/ or --data-dir
      Acquisition procedure (requires user's own Kaggle account & competition rules acceptance):
        kaggle competitions download -c instacart-market-basket-analysis -p data/research/
        unzip data/research/instacart-market-basket-analysis.zip -d data/research/
      Never downloads large public datasets automatically without explicit user action.
  - Dataset C (basketiq_synthetic): reproducible synthetic Indian supermarket dataset
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ai-service"))

from pipeline.provenance import LEGACY_FILES, INSTACART_FULL_FILES, check_dataset_files
from pipeline.synthetic_generator import generate_synthetic_dataset, load_basketiq_catalogue
from pipeline.preprocessing import preprocess_instacart_dataset, preprocess_canonical_csv_dataset


def main() -> int:
    parser = argparse.ArgumentParser(description="BasketIQ Local Dataset Verification & Ingestion")
    parser.add_argument("--data-dir", default=str(ROOT / "data" / "research"), help="Directory for public Instacart research CSVs")
    parser.add_argument("--verify-legacy", action="store_true", help="Verify legacy dataset in ai-service/dataset")
    parser.add_argument("--generate-synthetic", action="store_true", help="Generate reproducible BasketIQ synthetic Dataset C")
    parser.add_argument("--num-customers", type=int, default=1000, help="Number of synthetic customers")
    parser.add_argument("--num-orders", type=int, default=10000, help="Number of synthetic transactions")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic random seed")
    parser.add_argument("--preprocess-research", action="store_true", help="Preprocess local public research dataset if present")
    args = parser.parse_args()

    if args.verify_legacy:
        legacy_status = check_dataset_files(ROOT / "ai-service" / "dataset", LEGACY_FILES)
        print("Legacy Dataset A check:", json.dumps(legacy_status, indent=2))

    research_dir = Path(args.data_dir).resolve()
    research_status = check_dataset_files(research_dir, INSTACART_FULL_FILES)
    print(f"Checking public Instacart research files in {research_dir}:")
    for fn, meta in research_status["files"].items():
        mark = "OK" if meta["exists"] else "MISSING"
        print(f"  [{mark}] {fn} ({meta['bytes']} bytes)")

    if not research_status["all_present"]:
        print("\nPublic Kaggle Instacart dataset is not fully present locally.")
        print("Manual acquisition (do not expose Kaggle API tokens):")
        print("  1. Accept rules at https://www.kaggle.com/c/instacart-market-basket-analysis")
        print(f"  2. Download locally into {research_dir}")
        print("  3. Re-run with --preprocess-research")

    if args.preprocess_research:
        core_present = all(research_status["files"][f]["exists"] for f in LEGACY_FILES)
        if not core_present:
            print("Cannot preprocess research dataset: core CSVs missing.", file=sys.stderr)
            return 2
        catalogue = load_basketiq_catalogue()
        report = preprocess_instacart_dataset(
            input_dir=research_dir,
            output_dir=ROOT / "data" / "processed" / "instacart_research",
            source_dataset="instacart_research",
            basketiq_catalogue=catalogue,
        )
        print("Research preprocessing completed:", json.dumps(report["reconciliation"], indent=2))

    if args.generate_synthetic:
        syn_dir = ROOT / "data" / "processed" / "basketiq_synthetic"
        manifest = generate_synthetic_dataset(
            output_dir=syn_dir,
            num_customers=args.num_customers,
            num_transactions=args.num_orders,
            seed=args.seed,
        )
        print("Generated BasketIQ synthetic Dataset C:", json.dumps(manifest["parameters"], indent=2))
        catalogue = load_basketiq_catalogue()
        report = preprocess_canonical_csv_dataset(
            input_dir=syn_dir,
            output_dir=ROOT / "data" / "processed" / "basketiq_synthetic_clean",
            source_dataset="basketiq_synthetic",
            basketiq_catalogue=catalogue,
        )
        print("Synthetic preprocessing completed:", json.dumps(report["reconciliation"], indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
