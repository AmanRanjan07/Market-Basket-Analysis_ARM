import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from pipeline.provenance import ROOT_DIR, check_dataset_files, LEGACY_FILES
from pipeline.identity_mapping import canonicalize_customer_id, build_product_identity_mappings
from pipeline.synthetic_generator import generate_synthetic_dataset, load_basketiq_catalogue
from pipeline.preprocessing import preprocess_instacart_dataset, preprocess_canonical_csv_dataset
from pipeline.baskets import build_baskets
from pipeline.splits import build_train_test_splits
from pipeline.live_bridge import normalize_live_orders_to_dataframes, PII_FORBIDDEN_FIELDS


def test_legacy_dataset_preserved_and_verified():
    status = check_dataset_files(ROOT_DIR / "ai-service" / "dataset", LEGACY_FILES)
    assert status["all_present"] is True
    assert status["files"]["orders.csv"]["sha256"].startswith("607fc18f318e")
    assert status["files"]["order_products__prior.csv"]["sha256"].startswith("88c919713bd5")
    assert status["files"]["products.csv"]["sha256"].startswith("c80811086ee7")


def test_legacy_preprocessing_flags_anomalies_without_fabricating_dates(tmp_path):
    catalogue = load_basketiq_catalogue()
    report = preprocess_instacart_dataset(
        input_dir=ROOT_DIR / "ai-service" / "dataset",
        output_dir=tmp_path / "legacy_out",
        source_dataset="instacart_legacy",
        basketiq_catalogue=catalogue,
    )
    assert report["source_counts"]["source_orders"] == 300
    assert report["source_counts"]["source_order_items"] == 2068
    assert report["clean_transaction_count"] == 300
    assert report["temporal_coverage"]["has_calendar_dates"] is False
    anomalies = report["source_counts"]["legacy_anomalies"]
    assert anomalies["order_number_1_nonzero_days_since_prior"] == 74
    assert anomalies["order_number_1_reordered_items"] == 253
    assert anomalies["users_starting_above_order_number_1"] == 1
    assert report["split_summary"]["leakage_verified"] is True


def test_customer_and_product_identity_namespaces_prevent_collisions():
    assert canonicalize_customer_id("instacart_legacy", 1) == "instacart_legacy:1"
    assert canonicalize_customer_id("basketiq_live_app", "app_user:1") == "app_user:1"
    assert canonicalize_customer_id("basketiq_synthetic", "SYN-CUST-0001") == "basketiq_synthetic:SYN-CUST-0001"
    assert canonicalize_customer_id("instacart_legacy", 1) != canonicalize_customer_id("basketiq_live_app", 1)

    catalogue = load_basketiq_catalogue()
    # Research product with ambiguous/unknown name vs exact SKU
    research_prods = pd.DataFrame([
        {"product_id": "1", "product_name": "Chocolate Sandwich Cookies"},
        {"product_id": "2", "product_name": "Basmati Rice"},  # ambiguous / non-exact
    ])
    mappings_df, unmatched = build_product_identity_mappings(
        source_dataset="instacart_research",
        source_products_df=research_prods,
        basketiq_catalogue=catalogue,
    )
    assert len(mappings_df) == 2
    # Must NOT map Instacart product_id=1 onto BasketIQ product BIQ-001
    assert mappings_df.iloc[0]["canonical_product_id"] == "instacart_research:1"
    assert pd.isna(mappings_df.iloc[0]["basketiq_sku"])
    assert len(unmatched) == 2


def test_synthetic_generator_is_reproducible_and_explicitly_synthetic(tmp_path):
    m1 = generate_synthetic_dataset(tmp_path / "run1", num_customers=50, num_transactions=200, months=6, seed=99)
    m2 = generate_synthetic_dataset(tmp_path / "run2", num_customers=50, num_transactions=200, months=6, seed=99)
    assert m1["is_synthetic"] is True
    assert m1["files"]["orders.csv"]["sha256"] == m2["files"]["orders.csv"]["sha256"]
    assert m1["files"]["order_items.csv"]["sha256"] == m2["files"]["order_items.csv"]["sha256"]


def test_preprocessing_handles_missing_duplicates_invalid_and_cancelled(tmp_path):
    in_dir = tmp_path / "dirty"
    in_dir.mkdir()
    pd.DataFrame([
        {"product_id": "BIQ-001", "sku": "BIQ-001", "product_name": "Premium Aged Basmati Rice — 1 kg"},
        {"product_id": "BIQ-002", "sku": "BIQ-002", "product_name": "Royal Basmati Rice Family Pack — 5 kg"},
    ]).to_csv(in_dir / "products.csv", index=False)

    pd.DataFrame([
        {"order_id": "O1", "customer_id": "C1", "order_sequence": 1, "transaction_timestamp": "2026-01-01T10:00:00+05:30", "transaction_status": "COMPLETED", "is_synthetic": True},
        {"order_id": "O1", "customer_id": "C1", "order_sequence": 1, "transaction_timestamp": "2026-01-01T10:00:00+05:30", "transaction_status": "COMPLETED", "is_synthetic": True},  # exact dup
        {"order_id": "O2", "customer_id": "C1", "order_sequence": 2, "transaction_timestamp": "2026-01-05T11:00:00+05:30", "transaction_status": "CANCELLED", "is_synthetic": True},
        {"order_id": "O3", "customer_id": "C2", "order_sequence": 1, "transaction_timestamp": "2026-01-06T12:00:00+05:30", "transaction_status": "PAYMENT_FAILED", "is_synthetic": True},
        {"order_id": "O4", "customer_id": "C2", "order_sequence": 0, "transaction_timestamp": "2026-01-07T12:00:00+05:30", "transaction_status": "COMPLETED", "is_synthetic": True},  # invalid seq
        {"order_id": "O5", "customer_id": "C2", "order_sequence": 1, "transaction_timestamp": "bad-ts", "transaction_status": "COMPLETED", "is_synthetic": True},  # invalid ts
    ]).to_csv(in_dir / "orders.csv", index=False)

    pd.DataFrame([
        {"order_id": "O1", "product_id": "BIQ-001", "quantity": 1, "unit_price": 149.0, "currency": "INR"},
        {"order_id": "O1", "product_id": "BIQ-001", "quantity": 2, "unit_price": 149.0, "currency": "INR"},  # repeated qty -> sum=3
        {"order_id": "O1", "product_id": "BIQ-002", "quantity": 1, "unit_price": 699.0, "currency": "INR"},
        {"order_id": "O2", "product_id": "BIQ-001", "quantity": 1, "unit_price": 149.0, "currency": "INR"},  # cancelled
        {"order_id": "O3", "product_id": "BIQ-001", "quantity": 1, "unit_price": 149.0, "currency": "INR"},  # payment failed
        {"order_id": "O1", "product_id": "BIQ-999", "quantity": 1, "unit_price": 50.0, "currency": "INR"},  # invalid product
        {"order_id": "O1", "product_id": "BIQ-002", "quantity": -2, "unit_price": 699.0, "currency": "INR"},  # negative qty
        {"order_id": "O1", "product_id": "BIQ-002", "quantity": 1, "unit_price": -10.0, "currency": "INR"},  # negative price
        {"order_id": "ORPHAN", "product_id": "BIQ-001", "quantity": 1, "unit_price": 149.0, "currency": "INR"},  # orphan
    ]).to_csv(in_dir / "order_items.csv", index=False)

    catalogue = load_basketiq_catalogue()
    report = preprocess_canonical_csv_dataset(in_dir, tmp_path / "out", "basketiq_synthetic", catalogue)

    assert report["source_counts"]["exact_duplicate_orders_removed"] == 1
    assert report["source_counts"]["repeated_order_product_aggregated"] == 1
    assert report["cancelled_transaction_count"] == 1
    assert report["excluded_non_completed_transaction_count"] == 2
    assert report["clean_transaction_count"] == 1
    assert report["clean_order_item_count"] == 2
    assert report["rejected_quarantined_record_count"] == 6  # O4, O5 + 4 bad items

    cleaned = pd.read_csv(tmp_path / "out" / "cleaned_transactions.csv")
    qty_biq1 = cleaned.loc[cleaned["source_product_id"] == "BIQ-001", "quantity"].iloc[0]
    assert qty_biq1 == 3

    baskets = json.loads((tmp_path / "out" / "baskets.json").read_text(encoding="utf-8"))
    assert len(baskets) == 1
    assert baskets[0]["items"] == ["basketiq:BIQ-001", "basketiq:BIQ-002"]


def test_missing_columns_and_empty_dataset_handled(tmp_path):
    bad_dir = tmp_path / "bad"
    bad_dir.mkdir()
    pd.DataFrame([{"wrong_col": 1}]).to_csv(bad_dir / "orders.csv", index=False)
    pd.DataFrame([{"order_id": "1", "product_id": "1", "quantity": 1}]).to_csv(bad_dir / "order_items.csv", index=False)
    pd.DataFrame([{"product_id": "1", "product_name": "Item"}]).to_csv(bad_dir / "products.csv", index=False)
    with pytest.raises(ValueError, match="missing required columns"):
        preprocess_canonical_csv_dataset(bad_dir, tmp_path / "bad_out")

    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    pd.DataFrame(columns=["order_id", "customer_id", "transaction_status"]).to_csv(empty_dir / "orders.csv", index=False)
    pd.DataFrame(columns=["order_id", "product_id", "quantity"]).to_csv(empty_dir / "order_items.csv", index=False)
    pd.DataFrame(columns=["product_id", "product_name"]).to_csv(empty_dir / "products.csv", index=False)
    report = preprocess_canonical_csv_dataset(empty_dir, tmp_path / "empty_out")
    assert report["clean_transaction_count"] == 0
    assert report["basket_size_distribution"]["total_baskets"] == 0


def test_chronological_split_has_zero_leakage(tmp_path):
    syn_dir = tmp_path / "syn"
    generate_synthetic_dataset(syn_dir, num_customers=40, num_transactions=120, months=4, seed=7)
    catalogue = load_basketiq_catalogue()
    report = preprocess_canonical_csv_dataset(syn_dir, tmp_path / "syn_clean", "basketiq_synthetic", catalogue)
    assert report["split_summary"]["strategy"] == "CHRONOLOGICAL_TIMESTAMP_SPLIT"
    assert report["split_summary"]["leakage_verified"] is True
    assert report["split_summary"]["train_transactions"] + report["split_summary"]["test_transactions"] == report["clean_transaction_count"]


def test_live_bridge_normalization_contains_no_pii():
    orders = [
        {
            "orderId": 101,
            "orderNumber": "ORD-20261125-001",
            "pseudonymousCustomerId": "app_user:7",
            "orderStatus": "CONFIRMED",
            "totalAmount": 298.0,
            "currency": "INR",
            "createdAt": "2026-11-25T14:00:00",
            "items": [{"productId": 31, "sku": "BIQ-001", "productName": "Premium Aged Basmati Rice — 1 kg", "unitPrice": 149.0, "quantity": 2}],
        }
    ]
    catalogue = [{"id": 31, "sku": "BIQ-001", "name": "Premium Aged Basmati Rice — 1 kg"}]
    o_df, i_df, p_df = normalize_live_orders_to_dataframes(orders, catalogue)
    assert len(o_df) == 1
    assert o_df.iloc[0]["customer_id"] == "app_user:7"
    assert not PII_FORBIDDEN_FIELDS.intersection(o_df.columns)
    assert i_df.iloc[0]["quantity"] == 2
