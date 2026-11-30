"""Phase 9.1 External Real-World UCI Online Retail II Validation & API Tests."""

from __future__ import annotations

import csv
import datetime as dt
import json
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import main as ai_main
from enhanced_mba.config import WEIGHT_PROFILES
from enhanced_mba.scoring import compute_composite_bvs
from external_eval.config import (
    DATA_PROCESSED_DIR,
    DATASET_ID,
    PHASE4_EXT_DIR,
    PHASE5_EXT_DIR,
    PHASE9_EXT_DIR,
    is_non_merchandise_stock_code,
)
from external_eval.preprocessing import preprocess_uci_online_retail_ii
from external_eval.protocol import run_uci_leakage_audit
from external_eval.xlsx_reader import excel_serial_to_datetime, inspect_workbook_sheets
from research_eval.service import validate_dataset_id

AUTH_HEADERS = {"X-Internal-Secret": "test_phase9_uci_secret_123456"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("AI_INTERNAL_KEY", "test_phase9_uci_secret_123456")
    monkeypatch.setenv("ASSISTANT_PROVIDER_MODE", "mock")
    return TestClient(ai_main.app)


def _build_minimal_uci_xlsx(dest: Path) -> None:
    """Create a tiny valid OOXML workbook mirroring UCI schema & anomalies."""
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="Year 2010-2011" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )
    rels_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )
    # Dates starting 2010-12-01 10:00 (serial ~ 40513.4166667) -> increment 1 day per invoice
    rows = [
        ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"],
        # Clean invoice 1 (repeated line for 22697 + distinct 22699)
        ["536365", "22697", "GREEN REGENCY TEACUP AND SAUCER", "2", "40513.4166666667", "2.95", "17850", "United Kingdom"],
        ["536365", "22697", "GREEN REGENCY TEACUP AND SAUCER", "4", "40513.4166666667", "2.95", "17850", "United Kingdom"],
        ["536365", "22699", "ROSES REGENCY TEACUP AND SAUCER", "6", "40513.4166666667", "2.95", "17850", "United Kingdom"],
        # Exact duplicate of line 3 (should be deduplicated cleanly)
        ["536365", "22699", "ROSES REGENCY TEACUP AND SAUCER", "6", "40513.4166666667", "2.95", "17850", "United Kingdom"],
        # Cancelled invoice (C-prefix)
        ["C536366", "22697", "GREEN REGENCY TEACUP AND SAUCER", "-2", "40514.4166666667", "2.95", "17850", "United Kingdom"],
        # Non-positive quantity non-cancellation
        ["536367", "22697", "GREEN REGENCY TEACUP AND SAUCER", "0", "40515.4166666667", "2.95", "17850", "United Kingdom"],
        # Zero price
        ["536368", "22697", "GREEN REGENCY TEACUP AND SAUCER", "1", "40516.4166666667", "0", "17850", "United Kingdom"],
        # Non-merchandise rows (POST + GIFT_)
        ["536369", "POST", "POSTAGE", "1", "40517.4166666667", "15.0", "17850", "United Kingdom"],
        ["536369", "GIFT_0001_20", "Dotcomgiftshop Gift Voucher", "1", "40517.4166666667", "20.0", "17850", "United Kingdom"],
        ["536369", "22697", "GREEN REGENCY TEACUP AND SAUCER", "3", "40517.4166666667", "2.95", "17850", "United Kingdom"],
        # Guest checkout (missing Customer ID)
        ["536370", "22423", "REGENCY CAKESTAND 3 TIER", "1", "40518.5", "12.75", "", "United Kingdom"],
        # Future invoices to allow chronological 80/20 split cleanly
        ["536371", "22697", "GREEN REGENCY TEACUP AND SAUCER", "2", "40519.5", "2.95", "13085", "United Kingdom"],
        ["536372", "22699", "ROSES REGENCY TEACUP AND SAUCER", "2", "40520.5", "2.95", "13085", "United Kingdom"],
    ]

    cols = ["A", "B", "C", "D", "E", "F", "G", "H"]
    row_xml_parts = []
    for r_idx, row in enumerate(rows, start=1):
        cells_xml = []
        for c_idx, val in enumerate(row):
            ref = f"{cols[c_idx]}{r_idx}"
            if r_idx == 1 or c_idx in (0, 1, 2, 7) or (c_idx == 6 and not val):
                escaped = str(val).replace("&", "&amp;")
                cells_xml.append(f'<c r="{ref}" t="inlineStr"><is><t>{escaped}</t></is></c>')
            else:
                cells_xml.append(f'<c r="{ref}"><v>{val}</v></c>')
        row_xml_parts.append(f'<row r="{r_idx}">{"".join(cells_xml)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f'<sheetData>{"".join(row_xml_parts)}</sheetData>'
        "</worksheet>"
    )

    with zipfile.ZipFile(dest, "w") as zf:
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def test_excel_serial_date_and_sheet_inspector(tmp_path: Path):
    xlsx = tmp_path / "mini_uci.xlsx"
    _build_minimal_uci_xlsx(xlsx)
    meta = inspect_workbook_sheets(xlsx)
    assert meta["date1904"] is False
    assert meta["sheets"] == [("Year 2010-2011", "xl/worksheets/sheet1.xml")]
    ts = excel_serial_to_datetime("40513.4166666667", date1904=False)
    assert ts == dt.datetime(2010, 12, 1, 10, 0, 0)


def test_uci_preprocessing_cleaning_reconciliation_and_guest_isolation(tmp_path: Path):
    xlsx = tmp_path / "mini_uci.xlsx"
    out_dir = tmp_path / "processed"
    _build_minimal_uci_xlsx(xlsx)

    report = preprocess_uci_online_retail_ii(xlsx_path=xlsx, out_dir=out_dir)
    rc = report["raw_counts"]
    rec = report["reconciliation"]
    assert rc["raw_transaction_lines"] == 13
    assert rec["excluded_cancelled_rows"] == 1
    assert rec["excluded_nonpositive_qty_noncancel_rows"] == 1
    assert rec["excluded_nonpositive_price_rows"] == 1
    assert rec["excluded_non_merchandise_rows"] == 2
    assert rec["exact_duplicate_lines_removed"] == 1
    assert rec["repeated_invoice_sku_lines_aggregated"] == 1
    assert is_non_merchandise_stock_code("POST") is True
    assert is_non_merchandise_stock_code("GIFT_0001_20") is True
    assert is_non_merchandise_stock_code("22697") is False

    cc = report["clean_counts"]
    # Clean invoices: 536365, 536369, 536370 (guest), 536371, 536372 -> 5 invoices
    assert cc["clean_transaction_count"] == 5
    assert cc["invoices_missing_customer_id"] == 1
    assert cc["identified_customers"] == 2
    assert report["provenance"]["currency"] == "GBP"
    manifest = json.loads((out_dir / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert "strict_dataset_namespace_isolation" in manifest["identity_policy"]

    # Repeated (536365, 22697) rows qty 2 + 4 should aggregate to 6, without relabelling currency
    with (out_dir / "cleaned_transactions.csv").open("r", encoding="utf-8") as fh:
        lines = list(csv.DictReader(fh))
    match_line = [r for r in lines if r["raw_invoice"] == "536365" and r["stock_code"] == "22697"]
    assert len(match_line) == 1
    assert float(match_line[0]["quantity"]) == 6.0
    assert match_line[0]["currency"] == "GBP"
    assert match_line[0]["canonical_product_id"] == "uci_online_retail_ii:22697"


def test_real_uci_leakage_audit_and_frozen_protocol_integrity():
    audit = run_uci_leakage_audit()
    assert audit["audit_status"] == "PASSED"
    assert audit["train_test_tx_id_overlap"] == 0
    assert audit["sub_train_sub_val_tx_overlap"] == 0
    assert audit["chronology_respected"] is True
    assert audit["train_transactions"] == 31612
    assert audit["test_transactions"] == 7904

    proto = json.loads((PHASE9_EXT_DIR / "frozen_experimental_protocol.json").read_text(encoding="utf-8"))
    eval_doc = json.loads((PHASE9_EXT_DIR / "final_evaluation_results.json").read_text(encoding="utf-8"))
    assert proto["dataset_id"] == DATASET_ID
    assert "UNAVAILABLE" in proto["bvs_and_missing_components"]["profitability_policy"]
    assert proto["frozen_configuration_hash"] == eval_doc["frozen_configuration_hash"]
    assert len(proto["frozen_configuration_hash"]) == 64


def test_namespace_disjointness_across_three_datasets():
    uci_cat = (DATA_PROCESSED_DIR / "product_catalogue.csv").read_text(encoding="utf-8").splitlines()[1:20]
    assert len(uci_cat) > 0
    for line in uci_cat:
        canonical_id = line.split(",")[0]
        assert canonical_id.startswith("uci_online_retail_ii:")
        assert not canonical_id.startswith("BIQ-")
    assert validate_dataset_id("uci_online_retail_ii") == "uci_online_retail_ii"
    with pytest.raises(ValueError):
        validate_dataset_id("../etc/passwd")


def test_missing_profitability_weight_renormalization():
    # Balanced weights: A=0.30, R=0.25, P=0.15, S=0.10, N=0.10, T=0.10.
    # Without P (profitability=None), denominator is 0.85 -> exact convex renormalization!
    bvs = compute_composite_bvs(
        component_scores={
            "association_strength": 0.80,
            "customer_relevance": 0.60,
            "profitability": None,
            "stability": 0.90,
            "novelty": 0.40,
            "temporal_relevance": 0.50,
        },
        weight_profile=WEIGHT_PROFILES["balanced"],
    )
    assert "profitability" not in bvs["available_components"]
    ew = bvs["effective_weights"]
    assert ew["profitability"] == pytest.approx(0.0)
    assert sum(ew.values()) == pytest.approx(1.0)
    assert ew["association_strength"] == pytest.approx(0.30 / 0.85, abs=1e-4)
    assert ew["customer_relevance"] == pytest.approx(0.25 / 0.85, abs=1e-4)

    # Guest checkout: both customer_relevance=None and profitability=None -> denominator 0.60
    bvs_guest = compute_composite_bvs(
        component_scores={
            "association_strength": 0.80,
            "customer_relevance": None,
            "profitability": None,
            "stability": 0.90,
            "novelty": 0.40,
            "temporal_relevance": 0.50,
        },
        weight_profile=WEIGHT_PROFILES["balanced"],
    )
    assert bvs_guest["effective_weights"]["customer_relevance"] == pytest.approx(0.0)
    assert bvs_guest["effective_weights"]["profitability"] == pytest.approx(0.0)
    assert bvs_guest["effective_weights"]["association_strength"] == pytest.approx(0.30 / 0.60, abs=1e-4)


def test_uci_artifacts_parity_and_customer_rfm_honesty():
    parity_02 = json.loads((PHASE4_EXT_DIR / "algorithm_comparison.json").read_text(encoding="utf-8"))
    parity_015 = json.loads((PHASE4_EXT_DIR / "algorithm_comparison_0_015.json").read_text(encoding="utf-8"))
    assert parity_02["parity"]["parity_passed"] is True
    assert parity_015["parity"]["parity_passed"] is True
    assert parity_02["fp_growth"]["frequent_itemset_count"] == 335
    assert parity_015["fp_growth"]["frequent_itemset_count"] == 587

    rfm = json.loads((PHASE5_EXT_DIR / "rfm_segments.json").read_text(encoding="utf-8"))
    assert rfm["eligible_customers"] == 5183
    assert rfm["currency"] == "GBP"
    assert rfm["rfm_capability"] == "FULL_RFM"


def test_fastapi_uci_endpoints_and_security(client: TestClient):
    # Unauthenticated / wrong secret must be rejected (401/403)
    assert client.get("/analytics/overview?datasetId=uci_online_retail_ii").status_code in (401, 403)
    assert client.get(
        "/analytics/overview?datasetId=uci_online_retail_ii",
        headers={"X-Internal-Secret": "wrong_secret"},
    ).status_code in (401, 403)

    ov = client.get("/analytics/overview?datasetId=uci_online_retail_ii", headers=AUTH_HEADERS)
    assert ov.status_code == 200
    ov_json = ov.json()
    assert ov_json["datasetId"] == "uci_online_retail_ii"
    assert ov_json["isSynthetic"] is False
    assert ov_json["currency"] == "GBP"
    assert ov_json["currencySymbol"] == "£"
    assert ov_json["counts"]["cleanTransactions"] == 39516

    dq = client.get("/analytics/data-quality?datasetId=uci_online_retail_ii", headers=AUTH_HEADERS)
    assert dq.status_code == 200
    assert dq.json()["missingCustomerInvoices"] == 2922
    assert dq.json()["sourceCounts"]["raw_transaction_lines"] == 1067371
    assert dq.json()["topCountries"][0]["country"] == "United Kingdom"

    its = client.get("/analytics/itemsets?datasetId=uci_online_retail_ii", headers=AUTH_HEADERS)
    assert its.status_code == 200
    assert its.json()["benchmark"]["parity"]["parity_passed"] is True

    cust = client.get("/analytics/customers?datasetId=uci_online_retail_ii", headers=AUTH_HEADERS)
    assert cust.status_code == 200
    assert cust.json()["trainingCustomers"] == 5183
    assert cust.json()["currency"] == "GBP"
    assert cust.json()["rfmCapability"] == "FULL_RFM"

    temp = client.get("/analytics/temporal?datasetId=uci_online_retail_ii", headers=AUTH_HEADERS)
    assert temp.status_code == 200
    assert "Europe/London" in temp.json()["timezonePolicy"]
    assert len(temp.json()["heatmap7x24"]) == 168

    sim = client.post(
        "/analytics/bvs-lab/simulate",
        headers=AUTH_HEADERS,
        json={"datasetId": "uci_online_retail_ii", "basketItems": ["22697", "22699"], "weightProfile": "balanced"},
    )
    assert sim.status_code == 200
    sim_json = sim.json()
    assert sim_json["currency"] == "GBP"
    assert len(sim_json["enhancedRecommendations"]) > 0
    top_rec = sim_json["enhancedRecommendations"][0]
    assert top_rec["adminBreakdown"]["componentScores"]["profitability"] is None
    assert top_rec["adminBreakdown"]["effectiveWeights"]["profitability"] == 0.0
    assert sum(top_rec["adminBreakdown"]["effectiveWeights"].values()) == pytest.approx(1.0)

    reval = client.get("/analytics/research-evaluation?datasetId=uci_online_retail_ii", headers=AUTH_HEADERS)
    assert reval.status_code == 200
    rj = reval.json()
    assert rj["uciExternalEvaluation"]["frozenProtocol"]["dataset_id"] == "uci_online_retail_ii"
    ds_keys = {row["datasetId"] for row in rj["crossDatasetComparison"]["datasets"]}
    assert ds_keys == {"legacy_instacart", "uci_online_retail_ii", "basketiq_synthetic"}

    exp = client.get("/analytics/export?type=cross_dataset_csv", headers=AUTH_HEADERS)
    assert exp.status_code == 200
    assert "text/csv" in exp.headers.get("content-type", "")
    assert "uci_online_retail_ii" in exp.text
    assert "basketiq_synthetic" in exp.text
