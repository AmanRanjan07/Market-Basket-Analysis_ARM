"""
Strict Training-Only Basket Loader with Leakage Verification & Product Metadata Resolution.
Consumes Phase 3 processed artifacts without mixing held-out testing transactions or unrelated datasets.
"""

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from .config import ALLOWED_DATASETS, DEFAULT_CATALOGUE_PATH, DEFAULT_PROCESSED_ROOT, validate_dataset_id


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class LoadedTransactions:
    dataset_id: str
    split_name: str
    provenance: Dict[str, Any]
    transactions: List[Tuple[str, ...]]
    transaction_ids: List[str]
    quantities: List[Dict[str, float]]
    product_metadata: Dict[str, Dict[str, Any]]
    total_transactions: int
    distinct_products: int
    single_item_baskets: int
    multi_item_baskets: int
    avg_basket_size: float
    rejected_baskets: int
    test_transactions_excluded: int
    input_dataset_hash: str
    training_split_hash: str
    split_strategy: str
    leakage_verified: bool
    warnings: List[str] = field(default_factory=list)


def _load_catalogue_lookup(catalogue_path: Optional[Path] = DEFAULT_CATALOGUE_PATH) -> Dict[str, Dict[str, Any]]:
    if catalogue_path is None or not Path(catalogue_path).exists():
        return {}
    raw = json.loads(Path(catalogue_path).read_text(encoding="utf-8"))
    out: Dict[str, Dict[str, Any]] = {}
    for p in raw.get("products", []):
        sku = p.get("sku")
        if sku:
            out[sku] = p
    return out


def _build_product_metadata(
    processed_dir: Path,
    catalogue_by_sku: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    meta: Dict[str, Dict[str, Any]] = {}
    mapping_path = processed_dir / "product_identity_mappings.csv"
    products_path = processed_dir / "cleaned_products.csv"

    cat_by_cid: Dict[str, Dict[str, Any]] = {}
    if products_path.exists():
        pdf = pd.read_csv(products_path)
        for _, r in pdf.iterrows():
            pid = str(r.get("product_id", "")).strip()
            pname = str(r.get("product_name", "")).strip()
            sku = str(r["sku"]).strip() if "sku" in pdf.columns and pd.notna(r.get("sku")) else None
            cat_info = catalogue_by_sku.get(sku or pid, {})
            info = {
                "external_product_id": pid,
                "sku": sku or cat_info.get("sku"),
                "product_name": pname or cat_info.get("name") or pid,
                "category_slug": str(r.get("category_slug")) if "category_slug" in pdf.columns and pd.notna(r.get("category_slug")) else cat_info.get("categorySlug"),
                "category_name": str(r.get("category_name")) if "category_name" in pdf.columns and pd.notna(r.get("category_name")) else cat_info.get("categoryName"),
                "price": float(r["price"]) if "price" in pdf.columns and pd.notna(r.get("price")) else cat_info.get("price"),
                "unit": cat_info.get("unit"),
            }
            cat_by_cid[pid] = info

    if mapping_path.exists():
        mdf = pd.read_csv(mapping_path)
        for _, r in mdf.iterrows():
            cid = str(r.get("canonical_product_id", "")).strip()
            ext_id = str(r.get("external_product_id", "")).strip()
            ext_name = str(r.get("external_product_name", "")).strip()
            sku = str(r["basketiq_sku"]).strip() if "basketiq_sku" in mdf.columns and pd.notna(r.get("basketiq_sku")) else None
            if not cid:
                continue
            src_info = cat_by_cid.get(ext_id, {})
            cat_info = catalogue_by_sku.get(sku or "", {})
            meta[cid] = {
                "canonical_product_id": cid,
                "external_product_id": ext_id,
                "basketiq_sku": sku or None,
                "product_name": cat_info.get("name") or src_info.get("product_name") or ext_name or cid,
                "category_slug": cat_info.get("categorySlug") or src_info.get("category_slug"),
                "category_name": cat_info.get("categoryName") or src_info.get("category_name"),
                "price": cat_info.get("price") if cat_info.get("price") is not None else src_info.get("price"),
                "unit": cat_info.get("unit") or src_info.get("unit"),
                "mapping_verified": bool(r.get("verified", False)),
                "mapping_method": str(r.get("mapping_method", "")),
            }
    return meta


def load_training_transactions(
    dataset_id: str,
    processed_root: Path = DEFAULT_PROCESSED_ROOT,
    catalogue_path: Optional[Path] = DEFAULT_CATALOGUE_PATH,
    max_transactions: Optional[int] = None,
) -> LoadedTransactions:
    """
    Load strictly eligible TRAINING baskets from Phase 3 processed directories.
    Refuses test transactions and validates basket determinism and namespace isolation.
    """
    ds_id = validate_dataset_id(dataset_id)
    folder_name = ALLOWED_DATASETS.get(ds_id, f"{ds_id}_clean")
    processed_dir = Path(processed_root) / folder_name

    baskets_path = processed_dir / "baskets.json"
    split_path = processed_dir / "split_manifest.json"
    manifest_path = processed_dir / "dataset_manifest.json"

    for req in (baskets_path, split_path, manifest_path):
        if not req.exists():
            raise FileNotFoundError(f"Required Phase 3 processed artifact missing: {req}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    split_manifest = json.loads(split_path.read_text(encoding="utf-8"))
    raw_baskets = json.loads(baskets_path.read_text(encoding="utf-8"))

    train_id_list = split_manifest.get("train_transaction_ids", [])
    test_id_list = split_manifest.get("test_transaction_ids", [])
    train_id_set = set(train_id_list)
    test_id_set = set(test_id_list)

    overlap = train_id_set.intersection(test_id_set)
    if overlap:
        raise ValueError(f"Data leakage detected in split_manifest.json: {len(overlap)} overlapping train/test IDs.")

    catalogue_by_sku = _load_catalogue_lookup(catalogue_path)
    product_meta = _build_product_metadata(processed_dir, catalogue_by_sku)

    transactions: List[Tuple[str, ...]] = []
    transaction_ids: List[str] = []
    quantities: List[Dict[str, float]] = []
    seen_tx_ids = set()
    rejected = 0
    single_count = 0
    warnings: List[str] = []

    for row in raw_baskets:
        tx_id = row.get("canonical_transaction_id")
        if not tx_id or not isinstance(tx_id, str):
            rejected += 1
            continue
        if tx_id in test_id_set:
            continue
        if tx_id not in train_id_set:
            continue
        if tx_id in seen_tx_ids:
            rejected += 1
            warnings.append(f"Duplicate canonical_transaction_id skipped: {tx_id}")
            continue

        raw_items = row.get("items")
        if not isinstance(raw_items, list) or len(raw_items) == 0:
            rejected += 1
            continue

        cleaned_items = sorted({str(item).strip() for item in raw_items if item is not None and str(item).strip()})
        if not cleaned_items:
            rejected += 1
            continue

        seen_tx_ids.add(tx_id)
        transactions.append(tuple(cleaned_items))
        transaction_ids.append(tx_id)
        qty_map = row.get("quantities") if isinstance(row.get("quantities"), dict) else {k: 1.0 for k in cleaned_items}
        quantities.append({str(k): float(v) for k, v in qty_map.items() if str(k) in cleaned_items})
        if len(cleaned_items) == 1:
            single_count += 1

        if max_transactions is not None and len(transactions) >= max_transactions:
            break

    # Deterministic ordering across transactions for repeatable item mapping & hashing
    combined = sorted(zip(transaction_ids, transactions, quantities), key=lambda x: x[0])
    transaction_ids = [c[0] for c in combined]
    transactions = [c[1] for c in combined]
    quantities = [c[2] for c in combined]

    distinct_items = {item for basket in transactions for item in basket}
    n_tx = len(transactions)
    avg_len = round(sum(len(b) for b in transactions) / n_tx, 4) if n_tx else 0.0

    baskets_hash = sha256_file(baskets_path)
    split_hash = sha256_text(json.dumps(transaction_ids, separators=(",", ":")))

    return LoadedTransactions(
        dataset_id=ds_id,
        split_name="train",
        provenance=manifest.get("provenance", {"is_synthetic": True, "source_dataset": ds_id}),
        transactions=transactions,
        transaction_ids=transaction_ids,
        quantities=quantities,
        product_metadata=product_meta,
        total_transactions=n_tx,
        distinct_products=len(distinct_items),
        single_item_baskets=single_count,
        multi_item_baskets=n_tx - single_count,
        avg_basket_size=avg_len,
        rejected_baskets=rejected,
        test_transactions_excluded=len(test_id_set),
        input_dataset_hash=baskets_hash,
        training_split_hash=split_hash,
        split_strategy=split_manifest.get("strategy", "UNKNOWN"),
        leakage_verified=True,
        warnings=warnings,
    )


def load_transactions_from_baskets(
    baskets: List[List[str]],
    dataset_id: str = "fixture_validation",
    is_synthetic: bool = True,
    product_names: Optional[Dict[str, str]] = None,
) -> LoadedTransactions:
    """In-memory deterministic loader used for mathematical hand-calculated fixtures and unit tests."""
    transactions: List[Tuple[str, ...]] = []
    transaction_ids: List[str] = []
    quantities: List[Dict[str, float]] = []
    rejected = 0
    single_count = 0

    for idx, basket in enumerate(baskets, start=1):
        if not isinstance(basket, (list, tuple, set)):
            rejected += 1
            continue
        cleaned = sorted({str(x).strip() for x in basket if x is not None and str(x).strip()})
        if not cleaned:
            rejected += 1
            continue
        tx_id = f"{dataset_id}:T{idx:04d}"
        transaction_ids.append(tx_id)
        transactions.append(tuple(cleaned))
        quantities.append({item: 1.0 for item in cleaned})
        if len(cleaned) == 1:
            single_count += 1

    distinct_items = sorted({item for b in transactions for item in b})
    meta = {
        item: {
            "canonical_product_id": item,
            "external_product_id": item,
            "basketiq_sku": None,
            "product_name": (product_names or {}).get(item, item),
            "category_slug": None,
            "category_name": None,
            "price": None,
            "unit": None,
            "mapping_verified": True,
            "mapping_method": "FIXTURE",
        }
        for item in distinct_items
    }
    n_tx = len(transactions)
    avg_len = round(sum(len(b) for b in transactions) / n_tx, 4) if n_tx else 0.0
    serialized = json.dumps([list(b) for b in transactions], separators=(",", ":"))
    h = sha256_text(serialized)

    return LoadedTransactions(
        dataset_id=dataset_id,
        split_name="train",
        provenance={
            "dataset_group": "Validation Fixture",
            "is_synthetic": is_synthetic,
            "has_calendar_dates": False,
        },
        transactions=transactions,
        transaction_ids=transaction_ids,
        quantities=quantities,
        product_metadata=meta,
        total_transactions=n_tx,
        distinct_products=len(distinct_items),
        single_item_baskets=single_count,
        multi_item_baskets=n_tx - single_count,
        avg_basket_size=avg_len,
        rejected_baskets=rejected,
        test_transactions_excluded=0,
        input_dataset_hash=h,
        training_split_hash=h,
        split_strategy="FIXTURE_IN_MEMORY",
        leakage_verified=True,
    )
