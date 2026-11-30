"""
Dataset provenance tracking, SHA-256 verification, and local public-dataset status checks.
Separates Legacy Demonstration (A), Genuine Research (B), BasketIQ Synthetic (C), and Live Application (D).
"""

import hashlib
from pathlib import Path
from typing import Dict, Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

LEGACY_FILES = ("orders.csv", "order_products__prior.csv", "products.csv")
INSTACART_FULL_FILES = (
    "orders.csv",
    "order_products__prior.csv",
    "order_products__train.csv",
    "products.csv",
    "aisles.csv",
    "departments.csv",
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_dataset_files(data_dir: Path, required_files=LEGACY_FILES) -> Dict[str, Any]:
    data_dir = Path(data_dir)
    status = {}
    all_present = True
    for fn in required_files:
        p = data_dir / fn
        exists = p.exists() and p.is_file()
        status[fn] = {
            "exists": exists,
            "bytes": p.stat().st_size if exists else 0,
            "sha256": sha256_file(p) if exists else None,
        }
        if not exists:
            all_present = False
    return {
        "directory": str(data_dir),
        "all_present": all_present,
        "files": status,
    }


def describe_provenance(source_dataset: str) -> Dict[str, Any]:
    registry = {
        "instacart_legacy": {
            "dataset_group": "Dataset A — Legacy Historical Demonstration",
            "is_synthetic": True,
            "has_calendar_dates": False,
            "has_cancellation_status": False,
            "has_prices_or_costs": False,
            "description": "Original 300-order, 75-user, 30-product Instacart-format synthetic benchmark preserved unmodified.",
        },
        "instacart_research": {
            "dataset_group": "Dataset B — Genuine Public Research (Instacart)",
            "is_synthetic": False,
            "has_calendar_dates": False,
            "has_cancellation_status": False,
            "has_prices_or_costs": False,
            "description": "Public Instacart Market Basket Analysis dataset (Kaggle; non-commercial research use).",
        },
        "uci_online_retail": {
            "dataset_group": "Dataset B — Genuine Public Research (UCI Online Retail)",
            "is_synthetic": False,
            "has_calendar_dates": True,
            "has_cancellation_status": True,
            "has_prices_or_costs": False,
            "description": "UCI Machine Learning Repository Online Retail dataset with InvoiceDate and 'C' cancellations.",
        },
        "basketiq_synthetic": {
            "dataset_group": "Dataset C — BasketIQ Supermarket Synthetic Demonstration",
            "is_synthetic": True,
            "has_calendar_dates": True,
            "has_cancellation_status": True,
            "has_prices_or_costs": True,
            "description": "Reproducible synthetic Indian supermarket dataset aligned to BasketIQ SKUs (not real consumer data).",
        },
        "basketiq_live_app": {
            "dataset_group": "Dataset D — BasketIQ Application Orders (MySQL)",
            "is_synthetic": False,
            "has_calendar_dates": True,
            "has_cancellation_status": True,
            "has_prices_or_costs": True,
            "description": "Live store orders exported via protected pseudonymous internal analytics bridge.",
        },
    }
    return registry.get(
        source_dataset,
        {
            "dataset_group": f"Custom ({source_dataset})",
            "is_synthetic": False,
            "has_calendar_dates": False,
            "has_cancellation_status": False,
            "has_prices_or_costs": False,
            "description": "External transaction source.",
        },
    )
