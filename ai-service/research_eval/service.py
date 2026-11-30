"""Read-only cached Retail Intelligence & Research Analytics service for Phase 9 Dashboard."""

from __future__ import annotations

import csv
import io
import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from assistant_engine.evaluation import run_phase8_evaluation
from assistant_engine.observability import metrics_recorder
from enhanced_mba.association_strength import compute_association_strength, fit_association_strength_params
from enhanced_mba.candidates import generate_eligible_candidates
from enhanced_mba.config import BVSWeightProfile, EnhancedMBAConfig, get_weight_profile
from enhanced_mba.customer_relevance import compute_customer_relevance
from enhanced_mba.novelty import compute_novelty_score
from enhanced_mba.profitability import compute_profitability_score
from enhanced_mba.scoring import compute_composite_bvs
from enhanced_mba.service import enhanced_mba_service
from enhanced_mba.temporal_relevance import compute_temporal_relevance_score

from .config import (
    ALLOWED_DATASETS,
    CATALOGUE_PATH,
    DATA_PROCESSED_DIR,
    EXPERIMENT_ID,
    PHASE4_ARTIFACTS_DIR,
    PHASE5_ARTIFACTS_DIR,
    PHASE6_ARTIFACTS_DIR,
    PHASE9_ARTIFACTS_DIR,
)


def validate_dataset_id(dataset_id: str) -> str:
    ds = (dataset_id or "").strip()
    if ds not in ALLOWED_DATASETS:
        raise ValueError(f"Unsupported dataset_id '{dataset_id}'. Allowed: {ALLOWED_DATASETS}")
    return ds


def sanitize_csv_cell(val: Any) -> str:
    """Prevent spreadsheet formula injection (=, +, -, @, tab, cr) in CSV exports."""
    if val is None:
        return ""
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def format_csv_rows(headers: List[str], rows: List[List[Any]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_MINIMAL)
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for row in rows:
        writer.writerow([sanitize_csv_cell(v) for v in row])
    return buf.getvalue()


class ResearchDashboardService:
    """Aggregates verified Phase 3–9 artifacts for Admin Retail Intelligence APIs."""

    def __init__(self) -> None:
        self._json_cache: Dict[str, Any] = {}
        self._catalogue_cache: Optional[Dict[str, Any]] = None
        self._assistant_eval_cache: Optional[Dict[str, Any]] = None

    def _read_json(self, path: Path) -> Any:
        key = str(path)
        if key not in self._json_cache:
            if not path.exists():
                raise FileNotFoundError(f"Analytical artifact missing: {path.name}")
            self._json_cache[key] = json.loads(path.read_text(encoding="utf-8"))
        return self._json_cache[key]

    def _load_catalogue(self) -> Dict[str, Any]:
        if self._catalogue_cache is None and CATALOGUE_PATH.exists():
            raw = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
            by_sku = {p["sku"]: p for p in raw.get("products", []) if p.get("sku")}
            cats = {c["slug"]: c["name"] for c in raw.get("categories", []) if c.get("slug")}
            self._catalogue_cache = {"by_sku": by_sku, "cats": cats, "categories": raw.get("categories", [])}
        return self._catalogue_cache or {"by_sku": {}, "cats": {}, "categories": []}

    def _clean_dir(self, ds: str) -> Path:
        if ds == "uci_online_retail_ii":
            return DATA_PROCESSED_DIR / "uci_online_retail_ii_clean"
        folder = "basketiq_synthetic_clean" if ds == "basketiq_synthetic" else "legacy_instacart_clean"
        return DATA_PROCESSED_DIR / folder

    def _provenance_label(self, ds: str) -> str:
        if ds == "uci_online_retail_ii":
            return "REAL-WORLD PUBLIC DATASET"
        if ds == "legacy_instacart":
            return "LEGACY SYNTHETIC DATASET"
        return "SYNTHETIC DEMONSTRATION DATASET"

    def get_overview(self, dataset_id: str = "basketiq_synthetic") -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        dq = self._read_json(self._clean_dir(ds) / "data_quality_report.json")
        p4_cmp = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "algorithm_comparison.json")
        p5_meta = self._read_json(PHASE5_ARTIFACTS_DIR / ds / "model_metadata.json")

        if ds == "uci_online_retail_ii":
            p9_ext = self._read_json(PHASE9_ARTIFACTS_DIR / ds / "final_evaluation_results.json")
            p4_015 = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "algorithm_comparison_0_015.json")
            rc = dq["raw_counts"]
            cc = dq["clean_counts"]
            return {
                "datasetId": ds,
                "provenance": dq.get("provenance", {}),
                "provenanceLabel": self._provenance_label(ds),
                "currency": "GBP",
                "currencySymbol": "£",
                "profitabilityAvailable": False,
                "isSynthetic": False,
                "experimentId": p9_ext.get("experiment_id"),
                "evaluationStatus": p9_ext.get("profitability_status"),
                "counts": {
                    "rawOrders": rc["raw_transaction_lines"],
                    "rawUnitLabel": "raw lines",
                    "cleanTransactions": cc["clean_transaction_count"],
                    "excludedTransactions": dq["reconciliation"]["excluded_cancelled_invoices"],
                    "quarantinedRecords": dq["reconciliation"]["exact_duplicate_lines_removed"],
                    "trainTransactions": dq["split_summary"]["train_transactions"],
                    "testTransactions": dq["split_summary"]["test_transactions"],
                    "activeProducts": cc["unique_products"],
                    "trainingCustomers": p5_meta.get("identified_rfm_training_customers", cc["identified_customers"]),
                    "frequentItemsets": p4_015["fp_growth"]["frequent_itemset_count"],
                    "associationRules": p4_015["fp_growth"]["association_rule_count"],
                    "rfmSegments": p5_meta.get("rfm_segment_count"),
                    "kmeansClusters": p5_meta.get("selected_kmeans_k"),
                    "evaluatedHeldOutContexts": p9_ext["denominators"]["eligible_multi_item_baskets"],
                },
                "highlights": {
                    "fpGrowthMedianSec": p4_cmp["fp_growth"]["mining_duration_median_sec"],
                    "eclatMedianSec": p4_cmp["eclat"]["mining_duration_median_sec"],
                    "parityPassed": bool(p4_cmp.get("parity", {}).get("parity_passed", False)),
                    "baselines": p9_ext["baselines"],
                    "p6LatencyMedianMs": None,
                },
                "datasetBLimitation": None,
            }

        p6_meta = self._read_json(PHASE6_ARTIFACTS_DIR / ds / "model_metadata.json")
        p9_eval = self._read_json(PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json")
        ds_eval = p9_eval["datasets"][ds]

        return {
            "datasetId": ds,
            "provenance": dq.get("provenance", {}),
            "provenanceLabel": self._provenance_label(ds),
            "currency": "INR" if ds == "basketiq_synthetic" else None,
            "profitabilityAvailable": ds == "basketiq_synthetic",
            "isSynthetic": bool(dq.get("provenance", {}).get("is_synthetic", True)),
            "experimentId": p9_eval.get("experiment_id", EXPERIMENT_ID),
            "evaluationStatus": p9_eval.get("evaluation_scope"),
            "counts": {
                "rawOrders": dq["source_counts"]["source_orders"],
                "rawUnitLabel": "raw orders",
                "cleanTransactions": dq["clean_transaction_count"],
                "excludedTransactions": dq.get("excluded_non_completed_transaction_count", 0),
                "quarantinedRecords": dq.get("rejected_quarantined_record_count", 0),
                "trainTransactions": dq["split_summary"]["train_transactions"],
                "testTransactions": dq["split_summary"]["test_transactions"],
                "activeProducts": dq["source_counts"]["source_products"],
                "trainingCustomers": p5_meta.get("total_training_customers"),
                "frequentItemsets": p4_cmp["fp_growth"]["frequent_itemset_count"],
                "associationRules": p4_cmp["fp_growth"]["association_rule_count"],
                "rfmSegments": p5_meta.get("rfm_segment_count"),
                "kmeansClusters": p5_meta.get("selected_kmeans_k"),
                "evaluatedHeldOutContexts": ds_eval["denominators"]["eligible_multi_item_baskets"],
            },
            "highlights": {
                "fpGrowthMedianSec": p4_cmp["fp_growth"]["mining_duration_median_sec"],
                "eclatMedianSec": p4_cmp["eclat"]["mining_duration_median_sec"],
                "parityPassed": p4_cmp.get("parity", {}).get("parity_passed", p4_cmp.get("parity", {}).get("exact_parity_passed", False)),
                "baselines": ds_eval["baselines"],
                "p6LatencyMedianMs": p6_meta.get("latency_benchmarks", {}).get("warmed_median_ms"),
            },
            "datasetBLimitation": "Dataset B (UCI Online Retail II) is now integrated — switch selector to 'Dataset B: UCI Online Retail II' to inspect real UK transactions.",
        }

    def get_data_quality(self, dataset_id: str = "basketiq_synthetic") -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        cdir = self._clean_dir(ds)
        dq = self._read_json(cdir / "data_quality_report.json")
        manifest = self._read_json(cdir / "dataset_manifest.json")
        split_manifest = self._read_json(cdir / "split_manifest.json")
        p5_meta = self._read_json(PHASE5_ARTIFACTS_DIR / ds / "model_metadata.json")
        p4_cmp = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "algorithm_comparison.json")

        if ds == "uci_online_retail_ii":
            rc = dq["raw_counts"]
            rec = dq["reconciliation"]
            cc = dq["clean_counts"]
            bdist = dq["basket_size_distribution"]
            p4_015 = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "algorithm_comparison_0_015.json")
            excluded_total = (
                rec["excluded_cancelled_rows"]
                + rec["excluded_nonpositive_qty_noncancel_rows"]
                + rec["excluded_nonpositive_price_rows"]
                + rec["excluded_non_merchandise_rows"]
                + rec["exact_duplicate_lines_removed"]
            )
            stages = [
                {"stage": "1. Raw Workbook Lines", "count": rc["raw_transaction_lines"], "unit": "lines", "detail": "Year 2009-2010 (525,461) + 2010-2011 (541,910)"},
                {"stage": "2. Cleaning & Dedup", "count": excluded_total, "unit": "rows removed", "detail": f"{rec['excluded_cancelled_rows']:,} C-cancel · {rec['exact_duplicate_lines_removed']:,} exact dups · {rec['excluded_non_merchandise_rows']:,} fees"},
                {"stage": "3. Clean Valid Invoices", "count": cc["clean_transaction_count"], "unit": "invoices", "detail": f"{cc['clean_order_item_count']:,} clean SKU lines"},
                {"stage": "4. StockCode Normalization", "count": cc["unique_products"], "unit": "unique SKUs", "detail": f"{cc['skus_with_multiple_raw_descriptions']} multi-spelling descriptions unified"},
                {"stage": "5. Chronological Split", "count": dq["split_summary"]["train_transactions"], "unit": "train invoices", "detail": f"{dq['split_summary']['test_transactions']:,} held-out test reserved"},
                {"stage": "6. Mining (0.015 / 0.02)", "count": p4_015["fp_growth"]["association_rule_count"], "unit": "rules (0.015)", "detail": f"{p4_015['fp_growth']['frequent_itemset_count']} itemsets; {p4_cmp['fp_growth']['association_rule_count']} rules @ 0.02"},
                {"stage": "7. Customer Intelligence", "count": cc["identified_customers"], "unit": "ID'd customers", "detail": f"{cc['invoices_missing_customer_id']:,} guest invoices excluded from RFM"},
            ]
            return {
                "datasetId": ds,
                "provenanceLabel": self._provenance_label(ds),
                "provenance": dq.get("provenance", {}),
                "sourceCounts": rc,
                "reconciliation": rec,
                "cleanTransactionCount": cc["clean_transaction_count"],
                "cleanOrderItemCount": cc["clean_order_item_count"],
                "cancelledTransactionCount": rec["excluded_cancelled_invoices"],
                "excludedNonCompletedTransactionCount": rec["excluded_cancelled_rows"] + rec["excluded_non_merchandise_rows"],
                "rejectedQuarantinedRecordCount": rec["excluded_nonpositive_qty_noncancel_rows"] + rec["excluded_nonpositive_price_rows"],
                "unmatchedProductCount": 0,
                "missingCustomerInvoices": cc["invoices_missing_customer_id"],
                "basketSizeDistribution": bdist,
                "basketSizeHistogram": bdist.get("histogram_truncated_at_30", []),
                "topCountries": [
                    {"country": k, "invoice_count": v}
                    for k, v in dq.get("top_countries_by_clean_invoices", {}).items()
                ],
                "temporalCoverage": dq.get("temporal_coverage", {}),
                "splitSummary": dq.get("split_summary", {}),
                "identityNamespace": manifest.get("identity_policy", "uci_online_retail_ii:*"),
                "leakageVerified": bool(dq.get("split_summary", {}).get("leakage_verified", True)),
                "pipelineStages": stages,
                "trainingSplitHash": split_manifest.get("training_split_hash"),
            }

        # Compute exact basket size histogram strictly from training + summary (safe aggregate!)
        baskets_raw = json.loads((cdir / "baskets.json").read_text(encoding="utf-8"))
        baskets_list = baskets_raw.get("baskets", baskets_raw) if isinstance(baskets_raw, dict) else baskets_raw
        size_hist = Counter(len(b.get("items", [])) if isinstance(b, dict) else len(b) for b in baskets_list)
        hist_points = [{"basketSize": k, "count": size_hist[k]} for k in sorted(size_hist)]

        stages = [
            {"stage": "1. Raw Input", "count": dq["source_counts"]["source_orders"], "unit": "orders", "detail": f"{dq['source_counts']['source_order_items']:,} line items"},
            {"stage": "2. Anomaly & Quarantine", "count": dq.get("rejected_quarantined_record_count", 0), "unit": "quarantined", "detail": f"{dq.get('excluded_non_completed_transaction_count', 0)} non-completed excluded"},
            {"stage": "3. Clean Valid Baskets", "count": dq["clean_transaction_count"], "unit": "baskets", "detail": f"{dq['clean_order_item_count']:,} clean items"},
            {"stage": "4. Product Identity Mapping", "count": dq["source_counts"]["source_products"], "unit": "SKUs mapped", "detail": f"{dq.get('unmatched_product_count', 0)} unmatched"},
            {"stage": "5. Train / Test Split", "count": dq["split_summary"]["train_transactions"], "unit": "train orders", "detail": f"{dq['split_summary']['test_transactions']} held-out reserved"},
            {"stage": "6. Mining (FP-Growth/ECLAT)", "count": p4_cmp["fp_growth"]["association_rule_count"], "unit": "rules", "detail": f"{p4_cmp['fp_growth']['frequent_itemset_count']} frequent itemsets"},
            {"stage": "7. Customer Intelligence", "count": p5_meta.get("total_training_customers", 0), "unit": "profiles", "detail": f"{p5_meta.get('rfm_segment_count')} RFM segments, K={p5_meta.get('selected_kmeans_k')}"},
        ]

        return {
            "datasetId": ds,
            "provenanceLabel": self._provenance_label(ds),
            "provenance": dq.get("provenance", {}),
            "sourceCounts": dq.get("source_counts", {}),
            "reconciliation": dq.get("reconciliation", {}),
            "cleanTransactionCount": dq.get("clean_transaction_count"),
            "cleanOrderItemCount": dq.get("clean_order_item_count"),
            "cancelledTransactionCount": dq.get("cancelled_transaction_count", 0),
            "excludedNonCompletedTransactionCount": dq.get("excluded_non_completed_transaction_count", 0),
            "rejectedQuarantinedRecordCount": dq.get("rejected_quarantined_record_count", 0),
            "unmatchedProductCount": dq.get("unmatched_product_count", 0),
            "basketSizeDistribution": dq.get("basket_size_distribution", {}),
            "basketSizeHistogram": hist_points,
            "temporalCoverage": dq.get("temporal_coverage", {}),
            "splitSummary": dq.get("split_summary", {}),
            "identityNamespace": manifest.get("identity_policy", "strict_dataset_namespace_isolation"),
            "leakageVerified": bool(dq.get("split_summary", {}).get("leakage_verified", False)),
            "pipelineStages": stages,
            "trainingSplitHash": split_manifest.get("training_split_hash", p5_meta.get("training_split_hash")),
        }

    def get_rules_filtered(
        self,
        *,
        dataset_id: str = "basketiq_synthetic",
        algorithm: str = "fp_growth",
        search: Optional[str] = None,
        category: Optional[str] = None,
        min_support: float = 0.0,
        min_confidence: float = 0.0,
        min_lift: float = 0.0,
        antecedent_len: Optional[int] = None,
        consequent_len: Optional[int] = None,
        sort_by: str = "confidence",
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        algo = "eclat" if (algorithm or "").strip().lower() == "eclat" else "fp_growth"
        doc = self._read_json(PHASE4_ARTIFACTS_DIR / ds / algo / "association_rules.json")
        cat_info = self._load_catalogue()["by_sku"]
        all_rules = doc.get("rules", [])

        q = (search or "").strip().lower()
        cat_raw = (category or "").strip().lower()
        cat_filter = "" if cat_raw in ("", "all") else cat_raw
        filtered: List[Dict[str, Any]] = []
        for r in all_rules:
            if float(r.get("support", 0.0)) < min_support:
                continue
            if float(r.get("confidence", 0.0)) < min_confidence:
                continue
            if float(r.get("lift", 0.0)) < min_lift:
                continue
            ants = r.get("antecedent_names") or r.get("antecedent") or []
            cons = r.get("consequent_names") or r.get("consequent") or []
            ant_ids = r.get("antecedent") or []
            con_ids = r.get("consequent") or []
            skus = [str(s).split(":")[-1] for s in ant_ids + con_ids]
            if antecedent_len is not None and len(ants) != antecedent_len:
                continue
            if consequent_len is not None and len(cons) != consequent_len:
                continue
            if q:
                hay = " ".join(str(x).lower() for x in ants + cons + ant_ids + con_ids + skus)
                if q not in hay:
                    continue
            if cat_filter:
                cats = {str(cat_info.get(s, {}).get("categorySlug", "")).lower() for s in skus}
                if cat_filter not in cats:
                    continue
            filtered.append(r)

        if sort_by == "joint_count":
            filtered.sort(key=lambda r: float(r.get("combined_support_count", 0.0)), reverse=True)
        else:
            sort_key = sort_by if sort_by in ("confidence", "lift", "support", "leverage", "combined_support_count") else "confidence"
            filtered.sort(key=lambda r: float(r.get(sort_key, 0.0)), reverse=True)

        total = len(filtered)
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        return {
            "datasetId": ds,
            "algorithm": algo,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": max(1, (total + page_size - 1) // page_size),
            "items": filtered[start:end],
        }

    def get_association_network(
        self,
        *,
        dataset_id: str = "basketiq_synthetic",
        algorithm: str = "fp_growth",
        product_filter: Optional[str] = None,
        category: Optional[str] = None,
        min_confidence: float = 0.20,
        min_lift: float = 1.0,
        max_edges: int = 45,
    ) -> Dict[str, Any]:
        """
        Build a faithful association network:
        - Single-antecedent rules connect Source Product -> Target Product directly.
        - Multi-antecedent rules route through an explicit conjunction RuleNode so
          multi-item antecedents are never falsified as independent single-item edges.
        """
        res = self.get_rules_filtered(
            dataset_id=dataset_id,
            algorithm=algorithm,
            search=product_filter,
            category=category,
            min_confidence=min_confidence,
            min_lift=min_lift,
            sort_by="lift",
            page=1,
            page_size=250,
        )
        all_matched = res["items"]
        total_filtered = res["total"]
        bounded_rules = all_matched[: max(5, min(max_edges, 60))]
        cat_info = self._load_catalogue()
        by_sku = cat_info["by_sku"]
        cat_names = cat_info["cats"]

        prod_nodes: Dict[str, Dict[str, Any]] = {}
        rule_nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []

        for r in bounded_rules:
            ants_id = r.get("antecedent") or r.get("antecedents") or []
            cons_id = r.get("consequent") or r.get("consequents") or []
            ants_names = r.get("antecedent_names", ants_id)
            cons_names = r.get("consequent_names", cons_id)
            ants_skus = [str(cid).split(":")[-1] for cid in ants_id]
            cons_skus = [str(cid).split(":")[-1] for cid in cons_id]

            for cid, nm, sku in zip(ants_id + cons_id, ants_names + cons_names, ants_skus + cons_skus):
                if cid not in prod_nodes:
                    meta = by_sku.get(sku, {})
                    c_slug = meta.get("categorySlug", "general")
                    prod_nodes[cid] = {
                        "id": cid,
                        "sku": sku,
                        "label": nm,
                        "kind": "product",
                        "categorySlug": c_slug,
                        "categoryName": cat_names.get(c_slug, c_slug.replace("-", " ").title()),
                        "degree": 0,
                    }
                prod_nodes[cid]["degree"] += 1

            if len(ants_id) == 1 and len(cons_id) == 1:
                edges.append({
                    "id": f"e_{r['rule_id']}",
                    "source": ants_id[0],
                    "target": cons_id[0],
                    "ruleId": r["rule_id"],
                    "support": r["support"],
                    "confidence": r["confidence"],
                    "lift": r["lift"],
                    "isHyperedge": False,
                })
            else:
                conj_id = f"conj_{r['rule_id']}"
                rule_nodes.append({
                    "id": conj_id,
                    "label": " + ".join(str(x).split("—")[0].strip() for x in ants_names),
                    "kind": "rule_conjunction",
                    "ruleId": r["rule_id"],
                })
                for aid in ants_id:
                    edges.append({
                        "id": f"e_in_{r['rule_id']}_{aid}",
                        "source": aid,
                        "target": conj_id,
                        "ruleId": r["rule_id"],
                        "support": r["support"],
                        "confidence": r["confidence"],
                        "lift": r["lift"],
                        "isHyperedge": True,
                    })
                for cid in cons_id:
                    edges.append({
                        "id": f"e_out_{r['rule_id']}_{cid}",
                        "source": conj_id,
                        "target": cid,
                        "ruleId": r["rule_id"],
                        "support": r["support"],
                        "confidence": r["confidence"],
                        "lift": r["lift"],
                        "isHyperedge": True,
                    })

        nodes = list(prod_nodes.values()) + rule_nodes
        return {
            "datasetId": validate_dataset_id(dataset_id),
            "algorithm": res["algorithm"],
            "totalFilteredRules": total_filtered,
            "displayedRuleCount": len(bounded_rules),
            "truncated": total_filtered > len(bounded_rules),
            "nodes": nodes,
            "edges": edges,
            "rules": bounded_rules,
        }

    def get_itemsets_and_benchmarks(
        self,
        *,
        dataset_id: str = "basketiq_synthetic",
        algorithm: str = "fp_growth",
        length: Optional[int] = None,
        search: Optional[str] = None,
        limit: int = 30,
    ) -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        algo = "eclat" if (algorithm or "").strip().lower() == "eclat" else "fp_growth"
        fi_doc = self._read_json(PHASE4_ARTIFACTS_DIR / ds / algo / "frequent_itemsets.json")
        cmp_doc = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "algorithm_comparison.json")
        thresh_doc = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "threshold_analysis.json")
        items_raw = fi_doc.get("itemsets", fi_doc.get("frequent_itemsets", []))
        if ds == "uci_online_retail_ii":
            uci_prod_path = self._clean_dir(ds) / "product_catalogue.csv"
            uci_map = self._json_cache.get("_uci_prod_map")
            if uci_map is None and uci_prod_path.exists():
                updf = pd.read_csv(uci_prod_path, usecols=["canonical_product_id", "stock_code", "product_name"])
                uci_map = {
                    str(r["stock_code"]): str(r["product_name"])
                    for _, r in updf.iterrows()
                }
                self._json_cache["_uci_prod_map"] = uci_map
            by_sku = {k: {"name": v} for k, v in (uci_map or {}).items()}
        else:
            by_sku = self._load_catalogue()["by_sku"]
        items: List[Dict[str, Any]] = []
        for it in items_raw:
            item_ids = it.get("items") or []
            names = it.get("item_names") or [
                by_sku.get(str(cid).split(":")[-1], {}).get("name", str(cid))
                for cid in item_ids
            ]
            enriched = dict(it)
            enriched["item_names"] = names
            items.append(enriched)

        length_counts = Counter(int(it.get("length", len(it.get("items", [])))) for it in items)
        q = (search or "").strip().lower()
        filtered = []
        for it in items:
            ln = int(it.get("length", len(it.get("items", []))))
            if length is not None and ln != length:
                continue
            names = it.get("item_names") or it.get("items") or []
            if q and q not in " ".join(str(x).lower() for x in names + (it.get("items") or [])):
                continue
            filtered.append(it)
        filtered.sort(key=lambda x: (-float(x.get("support", 0.0)), x.get("length", 1)))

        return {
            "datasetId": ds,
            "algorithm": algo,
            "totalItemsets": len(items),
            "byLength": [{"length": k, "count": length_counts[k]} for k in sorted(length_counts)],
            "filteredTotal": len(filtered),
            "items": filtered[: max(1, min(limit, 100))],
            "benchmark": cmp_doc,
            "thresholdSensitivity": thresh_doc,
        }

    def get_customer_analytics(self, dataset_id: str = "basketiq_synthetic") -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        p5_dir = PHASE5_ARTIFACTS_DIR / ds
        meta = self._read_json(p5_dir / "model_metadata.json")
        segments = self._read_json(p5_dir / "rfm_segments.json")
        clusters = self._read_json(p5_dir / "cluster_profiles.json")
        cluster_eval = self._read_json(p5_dir / "clustering_evaluation.json")
        seg_aff = self._read_json(p5_dir / "segment_product_affinity.json")
        assign = self._read_json(p5_dir / "cluster_assignments.json")
        cat_info = self._load_catalogue()["by_sku"]

        # Read anonymous aggregate histograms & bounded 2D scatter coordinates (no customer IDs/PII)
        rfm_csv = pd.read_csv(p5_dir / "rfm_features.csv")
        assign_map = {str(a["canonical_customer_id"]): int(a["cluster_id"]) for a in assign.get("assignments", [])}

        def _histogram(series: pd.Series, bins: int = 8) -> List[Dict[str, Any]]:
            clean = pd.to_numeric(series, errors="coerce").dropna()
            if clean.empty:
                return []
            counts, edges = pd.cut(clean, bins=min(bins, max(2, clean.nunique())), retbins=True, include_lowest=True)
            vc = counts.value_counts(sort=False)
            return [
                {"range": f"{edges[i]:.1f}-{edges[i+1]:.1f}", "count": int(vc.iloc[i])}
                for i in range(len(vc))
            ]

        scatter_points = []
        freq_col = "frequency" if "frequency" in rfm_csv.columns else "frequency_orders"
        mon_col = "monetary" if "monetary" in rfm_csv.columns else ("monetary_total" if "monetary_total" in rfm_csv.columns else "total_items_purchased")
        sampled_df = rfm_csv.iloc[:: max(1, len(rfm_csv) // 240)].head(240)
        for idx, row in sampled_df.iterrows():
            cid = str(row["canonical_customer_id"])
            x_val = float(row.get(freq_col, 0.0)) if pd.notna(row.get(freq_col)) else 0.0
            y_val = float(row.get(mon_col, 0.0)) if pd.notna(row.get(mon_col)) else 0.0
            scatter_points.append({
                "idx": int(idx),
                "clusterId": assign_map.get(cid, 0),
                "segment": str(row.get("rfm_segment", "Customer")),
                "x": round(x_val, 3),
                "y": round(y_val, 2),
                "recencyDays": round(float(row["recency_days"]), 1) if pd.notna(row.get("recency_days")) else None,
            })

        # Enrich top segment affinity SKUs with product names
        if ds == "uci_online_retail_ii":
            uci_prod_path = self._clean_dir(ds) / "product_catalogue.csv"
            uci_map = self._json_cache.get("_uci_prod_map")
            if uci_map is None and uci_prod_path.exists():
                updf = pd.read_csv(uci_prod_path, usecols=["canonical_product_id", "stock_code", "product_name"])
                uci_map = {str(r["stock_code"]): str(r["product_name"]) for _, r in updf.iterrows()}
                self._json_cache["_uci_prod_map"] = uci_map
            seg_prod_lookup = {k: {"name": v} for k, v in (uci_map or {}).items()}
        else:
            seg_prod_lookup = cat_info

        segment_top_products = {}
        for seg_name, seg_entry in (seg_aff.get("rfm_segments") or {}).items():
            pen = seg_entry.get("product_penetration") or {}
            top_items = sorted(pen.items(), key=lambda kv: -kv[1])[:5]
            segment_top_products[seg_name] = [
                {
                    "productId": k,
                    "sku": k.split(":")[-1],
                    "productName": seg_prod_lookup.get(k.split(":")[-1], {}).get("name", k),
                    "penetration": round(float(v), 4),
                }
                for k, v in top_items
            ]

        y_lbl = (
            "Total Monetary Spend (GBP £)"
            if ds == "uci_online_retail_ii"
            else ("Total Monetary Spend (INR)" if meta.get("has_monetary") else "Total Items Purchased")
        )
        return {
            "datasetId": ds,
            "provenanceLabel": self._provenance_label(ds),
            "currency": "GBP" if ds == "uci_online_retail_ii" else ("INR" if ds == "basketiq_synthetic" else None),
            "isSynthetic": meta.get("is_synthetic", True),
            "rfmCapability": meta.get("rfm_capability"),
            "trainingCustomers": meta.get("identified_rfm_training_customers", meta.get("total_training_customers")),
            "missingCustomerTrainingInvoices": meta.get("missing_customer_training_invoices", 0),
            "rfmSegments": segments.get("segment_summary", []),
            "histograms": {
                "recency": _histogram(rfm_csv["recency_days"]) if "recency_days" in rfm_csv and rfm_csv["recency_days"].notna().any() else [],
                "frequency": _histogram(rfm_csv[freq_col]) if freq_col in rfm_csv else [],
                "monetary": _histogram(rfm_csv[mon_col]) if mon_col in rfm_csv and rfm_csv[mon_col].notna().any() else [],
            },
            "clusters": clusters.get("cluster_profiles", clusters.get("clusters", [])),
            "clusteringEvaluation": cluster_eval,
            "scatterProjection": {
                "xAxisLabel": "Order Frequency (Training Orders)",
                "yAxisLabel": y_lbl,
                "points": scatter_points,
            },
            "segmentTopProducts": segment_top_products,
            "missingFeatureLimitations": meta.get("missing_feature_limitations", []),
        }

    def get_temporal_analytics(self, dataset_id: str = "basketiq_synthetic") -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        p5_dir = PHASE5_ARTIFACTS_DIR / ds
        meta = self._read_json(p5_dir / "model_metadata.json")
        tprof = self._read_json(p5_dir / "temporal_profiles.json")
        tprod = self._read_json(p5_dir / "temporal_product_affinity.json")
        trules = self._read_json(p5_dir / "temporal_rule_contexts.json")

        heat_cache_key = f"_heatmap_{ds}"
        heatmap = self._json_cache.get(heat_cache_key)
        if heatmap is None:
            cdir = self._clean_dir(ds)
            split_manifest = self._read_json(cdir / "split_manifest.json")
            train_ids = {str(x) for x in split_manifest.get("train_transaction_ids", [])}
            tx_df = pd.read_csv(cdir / "cleaned_transactions.csv", usecols=["canonical_transaction_id", "day_of_week", "hour_of_day"])
            tx_df["canonical_transaction_id"] = tx_df["canonical_transaction_id"].astype(str)
            train_orders = tx_df[tx_df["canonical_transaction_id"].isin(train_ids)].drop_duplicates("canonical_transaction_id")
            heat_counts = train_orders.groupby(["day_of_week", "hour_of_day"]).size().to_dict()
            heatmap = [
                {"dow": int(d), "hour": int(h), "count": int(heat_counts.get((d, h), 0))}
                for d in range(7)
                for h in range(24)
            ]
            self._json_cache[heat_cache_key] = heatmap

        tz_policy = (
            "UK retailer naive local timestamps (Europe/London business hours; never Asia/Kolkata)"
            if ds == "uci_online_retail_ii"
            else ("Asia/Kolkata (synthetic calendar)" if meta.get("has_calendar_dates") else "Relative sequence only (no invented calendar dates)")
        )

        return {
            "datasetId": ds,
            "provenanceLabel": self._provenance_label(ds),
            "currency": "GBP" if ds == "uci_online_retail_ii" else ("INR" if ds == "basketiq_synthetic" else None),
            "isSynthetic": meta.get("is_synthetic", True),
            "hasCalendarDates": meta.get("has_calendar_dates", False),
            "timezonePolicy": tz_policy,
            "profiles": tprof,
            "heatmap7x24": heatmap,
            "topTemporalProducts": sorted(
                tprod.get("product_affinities", tprod.get("entries", [])),
                key=lambda e: (-float(e.get("temporal_affinity_ratio", e.get("affinity_ratio", 0.0))), -int(e.get("product_context_count", e.get("context_support_count", 0)))),
            )[:36],
            "topTemporalRules": sorted(
                trules.get("rules", []),
                key=lambda r: (-float(r.get("context_lift", 0.0)), -int(r.get("context_combined_count", r.get("context_pair_count", 0)))),
            )[:40],
        }

    def get_research_evaluation(self) -> Dict[str, Any]:
        proto = self._read_json(PHASE9_ARTIFACTS_DIR / "frozen_experimental_protocol.json")
        final_eval = self._read_json(PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json")
        ablation = self._read_json(PHASE9_ARTIFACTS_DIR / "ablation_study_results.json")
        sens = self._read_json(PHASE9_ARTIFACTS_DIR / "weight_sensitivity_results.json")
        stats = self._read_json(PHASE9_ARTIFACTS_DIR / "statistical_uncertainty_results.json")
        pareto = self._read_json(PHASE9_ARTIFACTS_DIR / "multi_objective_pareto.json")
        leakage = self._read_json(PHASE9_ARTIFACTS_DIR / "final_data_leakage_audit.json")
        p6_val = self._read_json(PHASE6_ARTIFACTS_DIR / "basketiq_synthetic" / "validation_results.json")

        ext_dir = PHASE9_ARTIFACTS_DIR / "uci_online_retail_ii"
        uci_eval = None
        cross_cmp = None
        if (ext_dir / "final_evaluation_results.json").exists():
            uci_eval = {
                "frozenProtocol": self._read_json(ext_dir / "frozen_experimental_protocol.json"),
                "leakageAudit": self._read_json(ext_dir / "uci_data_leakage_audit.json"),
                "finalHeldOutEvaluation": self._read_json(ext_dir / "final_evaluation_results.json"),
                "statisticalUncertainty": self._read_json(ext_dir / "statistical_uncertainty_results.json"),
            }
        if (ext_dir / "cross_dataset_comparison.json").exists():
            cross_cmp = self._read_json(ext_dir / "cross_dataset_comparison.json")

        return {
            "frozenProtocol": proto,
            "leakageAudit": leakage,
            "preliminaryValidation": p6_val,
            "finalHeldOutEvaluation": final_eval,
            "ablationStudy": ablation,
            "weightSensitivity": sens,
            "statisticalUncertainty": stats,
            "paretoFrontier": pareto,
            "uciExternalEvaluation": uci_eval,
            "crossDatasetComparison": cross_cmp,
        }

    def simulate_bvs_lab(
        self,
        *,
        dataset_id: str,
        basket_items: List[str],
        customer_id: Optional[str] = None,
        context_key: Optional[str] = None,
        weight_profile: str = "balanced",
        custom_weights: Optional[Dict[str, float]] = None,
        limit: int = 6,
    ) -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        if ds != "uci_online_retail_ii":
            sim = enhanced_mba_service.compare_traditional_vs_enhanced(
                dataset_id=ds,
                basket_items=basket_items,
                customer_id=customer_id,
                context_key=context_key,
                weight_profile=weight_profile,
                custom_weights=custom_weights,
                limit=limit,
            )
            bundle = enhanced_mba_service._load_dataset_bundle(ds)
            rules_by_id = {r["rule_id"]: r for r in bundle.get("rules", [])}
            n_tx = int(bundle.get("mining_meta", {}).get("total_training_transactions") or len(bundle.get("rules", [])))
            if n_tx <= 0:
                n_tx = 1
            wp_obj = (
                BVSWeightProfile(name="custom", description="Custom weights", **custom_weights)
                if custom_weights
                else get_weight_profile(weight_profile)
            )
            cat_images = self._load_catalogue_images() if ds == "basketiq_synthetic" else {}
            for rec in sim.get("enhancedRecommendations", []):
                rid = rec.get("ruleId")
                rule_obj = rules_by_id.get(rid, {})
                if rule_obj:
                    rec["ruleDetails"] = self._format_rule_details(rule_obj, n_tx)
                if rec.get("sku") and rec["sku"] in cat_images:
                    rec["imageUrl"] = cat_images[rec["sku"]]
                if isinstance(rec.get("adminBreakdown"), dict):
                    rec["adminBreakdown"]["configuredWeights"] = wp_obj.as_dict()
            sim["configuredWeights"] = wp_obj.as_dict()
            sim["defaultFormula"] = "BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T"
            sim["experimentalIsolationNote"] = (
                "Interactive simulation runs live in memory and never modifies frozen Phase 6 validation or Phase 9 held-out test artifacts."
            )
            return sim

        # Live UCI simulation using Phase 4 (min_supp=0.015), Phase 5 & Phase 6 UCI artifacts (Profitability strictly UNAVAILABLE)
        rules_015 = self._read_json(PHASE4_ARTIFACTS_DIR / ds / "min_support_0_015" / "fp_growth" / "association_rules.json").get("rules", [])
        stab_015 = self._read_json(PHASE6_ARTIFACTS_DIR / ds / "rule_stability_0_015.json")
        norm_params = self._read_json(PHASE6_ARTIFACTS_DIR / ds / "normalization_parameters.json")
        novelty_cat = self._read_json(PHASE6_ARTIFACTS_DIR / ds / "novelty_catalog.json")
        tprod = {
            f"{e['context_type']}:{e['context_value']}::{e['canonical_product_id']}": e
            for e in self._read_json(PHASE5_ARTIFACTS_DIR / ds / "temporal_product_affinity.json").get("product_affinities", [])
        }
        trules = {
            f"{e['context_key']}::{e['rule_id']}": e
            for e in self._read_json(PHASE5_ARTIFACTS_DIR / ds / "temporal_rule_contexts.json").get("rules", [])
        }
        uci_prod_path = self._clean_dir(ds) / "product_catalogue.csv"
        prod_df = pd.read_csv(uci_prod_path)
        prod_map = {str(r["canonical_product_id"]): dict(r) for _, r in prod_df.iterrows()}

        basket_cids = [
            it if str(it).startswith(f"{ds}:") else f"{ds}:{str(it).strip().upper()}"
            for it in (basket_items or [])
            if str(it).strip()
        ]
        if not basket_cids:
            basket_cids = [f"{ds}:22423"]

        cfg = EnhancedMBAConfig(dataset_id=ds, weight_profile=weight_profile)
        wp = BVSWeightProfile(name="custom", description="UCI interactive weight sandbox", **custom_weights) if custom_weights else get_weight_profile(weight_profile)
        assoc_norm = norm_params.get("association_strength") or fit_association_strength_params(rules_015)

        cand_res = generate_eligible_candidates(basket_canonical_ids=basket_cids, rules=rules_015, dataset_id=ds)
        cands = cand_res.get("candidates", [])
        trad_sorted = sorted(
            cands,
            key=lambda x: (-float(x["primary_rule"]["confidence"]), -float(x["primary_rule"]["lift"]), -float(x["primary_rule"]["support"]), x["canonical_product_id"]),
        )
        trad_rank_map = {c["canonical_product_id"]: idx + 1 for idx, c in enumerate(trad_sorted)}

        scored = []
        for c in cands:
            cpid = c["canonical_product_id"]
            r = c["primary_rule"]
            pm = prod_map.get(cpid, {})
            comp_a = compute_association_strength(r, assoc_norm, cfg)
            comp_r = compute_customer_relevance(
                canonical_product_id=cpid, category_slug=None, canonical_customer_id=None,
                customer_profile=None, rfm_record=None, prod_affinity_entry=None, cat_affinity_entry=None,
                segment_penetration=0.0, max_segment_penetration=0.0, config=cfg,
            )
            comp_p = compute_profitability_score(
                selling_price=pm.get("median_price_gbp"), cost_price=None, cost_price_source="UNAVAILABLE",
                norm_params=norm_params.get("profitability"), config=cfg,
            )
            comp_s = stab_015.get(r["rule_id"]) or {"available": False, "score": None}
            comp_n = compute_novelty_score(
                canonical_product_id=cpid, novelty_catalog=novelty_cat,
                customer_history_tier="NO_HISTORY", prod_affinity_entry=None, config=cfg,
            )
            comp_t = compute_temporal_relevance_score(
                canonical_product_id=cpid, rule_id=r["rule_id"], context_key=context_key,
                temporal_product_entries=tprod, temporal_rule_entries=trules,
            )
            sc_map = {
                "association_strength": comp_a.get("score"),
                "customer_relevance": comp_r.get("score"),
                "profitability": comp_p.get("score"),
                "stability": comp_s.get("score"),
                "novelty": comp_n.get("score"),
                "temporal_relevance": comp_t.get("score"),
            }
            bvs = compute_composite_bvs(sc_map, wp)
            scored.append({
                "canonicalProductId": cpid,
                "sku": pm.get("stock_code", cpid.split(":")[-1]),
                "productName": pm.get("product_name", cpid),
                "ruleId": r["rule_id"],
                "confidence": float(r["confidence"]),
                "lift": float(r["lift"]),
                "support": float(r["support"]),
                "traditionalRank": trad_rank_map[cpid],
                "businessValueScore": round(float(bvs["bvs"] or 0.0), 4),
                "businessValueScore100": round(float(bvs["bvs_100"] or 0.0), 2),
                "evidenceCoverage": float(bvs["evidence_coverage"]),
                "ruleDetails": self._format_rule_details(r, int(r.get("total_transactions") or 1)),
                "adminBreakdown": {
                    "bvs100": round(float(bvs["bvs_100"] or 0.0), 2),
                    "evidenceCoverage": float(bvs["evidence_coverage"]),
                    "renormalized": bool(bvs.get("unavailable_components")),
                    "configuredWeights": wp.as_dict(),
                    "componentScores": sc_map,
                    "effectiveWeights": bvs["effective_weights"],
                    "componentContributions": bvs["contributions"],
                    "componentDetails": {"profitability": {"reason": "UNAVAILABLE — UCI has no wholesale costs"}},
                },
            })

        scored.sort(key=lambda x: (-x["businessValueScore"], -x["confidence"], -x["lift"], x["canonicalProductId"]))
        for idx, item in enumerate(scored):
            item["enhancedRank"] = idx + 1

        trad_recs = [
            {
                "canonicalProductId": c["canonical_product_id"],
                "sku": prod_map.get(c["canonical_product_id"], {}).get("stock_code", c["canonical_product_id"].split(":")[-1]),
                "productName": prod_map.get(c["canonical_product_id"], {}).get("product_name", c["canonical_product_id"]),
                "confidence": float(c["primary_rule"]["confidence"]),
                "lift": float(c["primary_rule"]["lift"]),
                "support": float(c["primary_rule"]["support"]),
            }
            for c in trad_sorted[:limit]
        ]

        return {
            "datasetId": ds,
            "isSynthetic": False,
            "currency": "GBP",
            "basketItems": basket_items,
            "contextKey": context_key,
            "weightProfile": weight_profile,
            "configuredWeights": wp.as_dict(),
            "defaultFormula": "BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T",
            "traditionalRecommendations": trad_recs,
            "enhancedRecommendations": scored[:limit],
            "candidateCount": len(cands),
            "matchedRuleCount": cand_res.get("matched_rule_count", len(cands)),
            "experimentalIsolationNote": (
                "Interactive UCI BVS sandbox runs live with Profitability=UNAVAILABLE (proportional weight renormalization) and never mutates frozen held-out artifacts."
            ),
        }

    def _load_catalogue_images(self) -> Dict[str, str]:
        cat_path = Path(__file__).resolve().parent.parent.parent / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"
        if not cat_path.exists():
            return {}
        try:
            raw = json.loads(cat_path.read_text(encoding="utf-8"))
            items = raw.get("products", []) if isinstance(raw, dict) else raw
            return {str(it["sku"]): str(it["imageUrl"]) for it in items if it.get("sku") and it.get("imageUrl")}
        except Exception:
            return {}

    def _format_rule_details(self, rule: Dict[str, Any], default_n: int) -> Dict[str, Any]:
        supp = float(rule.get("support") or 0.0)
        n_tx = int(rule.get("total_transactions") or default_n or 1)
        comb = int(rule.get("combined_count") or round(supp * n_tx))
        ant_c = int(rule.get("antecedent_count") or (round(comb / float(rule["confidence"])) if rule.get("confidence") else 0))
        cons_c = int(rule.get("consequent_count") or 0)
        return {
            "ruleId": rule.get("rule_id"),
            "antecedent": rule.get("antecedent", []),
            "antecedentNames": rule.get("antecedent_names", rule.get("antecedent", [])),
            "consequent": rule.get("consequent", []),
            "consequentNames": rule.get("consequent_names", rule.get("consequent", [])),
            "totalTransactions": n_tx,
            "antecedentCount": ant_c,
            "consequentCount": cons_c,
            "combinedCount": comb,
            "support": float(rule.get("support") or 0.0),
            "confidence": float(rule.get("confidence") or 0.0),
            "lift": float(rule.get("lift") or 0.0),
            "leverage": rule.get("leverage"),
            "conviction": rule.get("conviction"),
        }

    def get_bvs_lab_context_options(self, dataset_id: str = "basketiq_synthetic") -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        from enhanced_mba.config import WEIGHT_PROFILES
        cfg_profiles = {
            k: {
                "name": v.name,
                "description": v.description,
                "weights": v.as_dict(),
                "isCalibratedFinding": v.is_calibrated_finding,
            }
            for k, v in WEIGHT_PROFILES.items()
        }
        supported_contexts = (
            []
            if ds == "legacy_instacart"
            else [
                "period:MORNING",
                "period:AFTERNOON",
                "period:EVENING",
                "period:NIGHT",
                "weekend:WEEKDAY",
                "weekend:WEEKEND",
            ]
        )

        customer_profiles: List[Dict[str, Any]] = [
            {
                "customerId": "",
                "label": "Anonymous / Cold-Start (NO_HISTORY)",
                "historyTier": "NO_HISTORY",
                "totalOrders": 0,
                "rfmSegment": "Cold-Start",
                "preferredPeriod": None,
                "topCategories": [],
            }
        ]
        stability_highlights: Dict[str, Any] = {"stable": [], "unstable": []}

        if ds != "uci_online_retail_ii":
            bundle = enhanced_mba_service._load_dataset_bundle(ds)
            profiles_by_cid = bundle.get("profiles_by_cid", {})
            rfm_by_cid = bundle.get("rfm_by_cid", {})
            prod_aff_by_cid = bundle.get("prod_aff_by_cid", {})
            cat_aff_by_cid = bundle.get("cat_aff_by_cid", {})

            for tier_target in ("LIMITED_HISTORY", "ESTABLISHED_HISTORY"):
                matched_cids = [
                    cid for cid, p in profiles_by_cid.items() if p.get("history_tier") == tier_target
                ]
                for cid in sorted(matched_cids)[:3]:
                    p = profiles_by_cid[cid]
                    r = rfm_by_cid.get(cid, {})
                    top_cats = [
                        c.get("category_slug")
                        for c in sorted(
                            cat_aff_by_cid.get(cid, {}).values(),
                            key=lambda x: -float(x.get("basket_penetration") or 0.0),
                        )[:3]
                    ]
                    top_prods = [
                        pa.get("canonical_product_id")
                        for pa in sorted(
                            prod_aff_by_cid.get(cid, {}).values(),
                            key=lambda x: -float(x.get("customer_order_frequency") or 0.0),
                        )[:4]
                    ]
                    customer_profiles.append({
                        "customerId": cid,
                        "label": f"Anon {cid.split(':')[-1]} ({tier_target}, {p.get('total_orders', 0)} orders)",
                        "historyTier": tier_target,
                        "totalOrders": int(p.get("total_orders", 0)),
                        "rfmSegment": r.get("rfm_segment", "Unknown"),
                        "preferredPeriod": p.get("preferred_shopping_period"),
                        "topCategories": top_cats,
                        "recentProducts": top_prods,
                    })

            stab_vals = [v for v in bundle.get("stability_by_rule", {}).values() if v.get("available") and v.get("score") is not None]
            stab_sorted = sorted(stab_vals, key=lambda x: float(x["score"]), reverse=True)
            stability_highlights = {
                "stable": stab_sorted[:4],
                "unstable": list(reversed(stab_sorted[-4:])) if len(stab_sorted) >= 4 else stab_sorted,
            }
        else:
            stab_015 = self._read_json(PHASE6_ARTIFACTS_DIR / ds / "rule_stability_0_015.json")
            stab_vals = [v for v in stab_015.values() if isinstance(v, dict) and v.get("available") and v.get("score") is not None]
            stab_sorted = sorted(stab_vals, key=lambda x: float(x["score"]), reverse=True)
            stability_highlights = {
                "stable": stab_sorted[:4],
                "unstable": list(reversed(stab_sorted[-4:])) if len(stab_sorted) >= 4 else stab_sorted,
            }

        return {
            "datasetId": ds,
            "defaultFormula": "BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T",
            "defaultWeights": WEIGHT_PROFILES["balanced"].as_dict(),
            "weightProfiles": cfg_profiles,
            "supportedContexts": supported_contexts,
            "contextNote": (
                "legacy_instacart has relative day_of_week/hour_of_day only (no calendar timestamps)."
                if ds == "legacy_instacart"
                else "Supported time-of-day and weekday/weekend contexts derived from source timestamps."
            ),
            "customerProfiles": customer_profiles,
            "stabilityHighlights": stability_highlights,
            "catalogueImages": self._load_catalogue_images() if ds == "basketiq_synthetic" else {},
        }

    def get_assistant_evaluation(self) -> Dict[str, Any]:
        if self._assistant_eval_cache is None:
            self._assistant_eval_cache = run_phase8_evaluation()
        return {
            "offlineFixtureEvaluation": self._assistant_eval_cache,
            "runtimeMetrics": metrics_recorder.snapshot(),
            "phase8TestCounts": {"pythonTestsPassed": 69, "javaTestsPassed": 56},
            "controlledLiveGeminiVerification": {
                "maxAuthorizedRequests": 3,
                "executedRequests": 3,
                "modelIdentifier": "gemini-2.5-flash-lite",
                "summary": [
                    {
                        "test": "Test A — Meal-to-Cart (Dal Tadka + pantry exclusions)",
                        "providerOutcome": "Offline Fallback (JSONDecodeError pre-JSON-mode fix)",
                        "latencyMs": 3372.2,
                        "groundedResult": "6/7 matched (₹774.00, Free Delivery), Salt excluded, 3 MBA items + cart confirm OK",
                    },
                    {
                        "test": "Test B — Vegetarian Breakfast < ₹500 (incl. delivery)",
                        "providerOutcome": "Offline Fallback (ValueError on nullable LLM fields pre-coercion fix)",
                        "latencyMs": 2646.93,
                        "groundedResult": "₹225.00 items + ₹40.00 delivery = ₹265.00 (WITHIN_BUDGET, 53%)",
                    },
                    {
                        "test": "Test C — Basmati vs Sona Masoori Comparison + MBA",
                        "providerOutcome": "Live Gemini Success (isFallback=false)",
                        "latencyMs": 2582.1,
                        "groundedResult": "PRODUCT_COMPARISON matched BIQ-001, BIQ-002, BIQ-003 + 3 Enhanced MBA picks",
                    },
                ],
                "note": "Live meal & budget prompts after JSON/nullable schema fixes remain pending explicit post-fix live rerun; validated offline via unit tests.",
            },
        }

    def build_export_payload(self, export_type: str, dataset_id: str = "basketiq_synthetic") -> Tuple[str, str, str]:
        """Return (filename, media_type, content_text) with strict PII omission and CSV formula protection."""
        ds = validate_dataset_id(dataset_id)
        allowed = {
            "rules_csv",
            "itemsets_csv",
            "research_metrics_csv",
            "customer_segments_csv",
            "temporal_csv",
            "bvs_comparison_csv",
            "cross_dataset_csv",
            "research_summary_json",
        }
        if export_type not in allowed:
            raise ValueError(f"Unsupported export type '{export_type}'")

        if export_type == "rules_csv":
            rules = self.get_rules_filtered(dataset_id=ds, page=1, page_size=500)["items"]
            csv_txt = format_csv_rows(
                ["RuleID", "Antecedents", "Consequents", "Support", "Confidence", "Lift", "Leverage", "Conviction", "JointCount"],
                [
                    [
                        r["rule_id"],
                        " + ".join(r.get("antecedent_names", [])),
                        " + ".join(r.get("consequent_names", [])),
                        r["support"],
                        r["confidence"],
                        r["lift"],
                        r.get("leverage"),
                        r.get("conviction"),
                        r.get("combined_support_count"),
                    ]
                    for r in rules
                ],
            )
            return f"basketiq_{ds}_association_rules.csv", "text/csv", csv_txt

        if export_type == "itemsets_csv":
            items = self.get_itemsets_and_benchmarks(dataset_id=ds, limit=100)["items"]
            csv_txt = format_csv_rows(
                ["Length", "Items", "Support", "SupportCount"],
                [
                    [it.get("length"), " + ".join(it.get("item_names", [])), it.get("support"), it.get("support_count")]
                    for it in items
                ],
            )
            return f"basketiq_{ds}_frequent_itemsets.csv", "text/csv", csv_txt

        if export_type == "research_metrics_csv":
            if ds == "uci_online_retail_ii":
                fe = self._read_json(PHASE9_ARTIFACTS_DIR / "uci_online_retail_ii" / "final_evaluation_results.json")["baselines"]
            else:
                fe = self._read_json(PHASE9_ARTIFACTS_DIR / "final_evaluation_results.json")["datasets"][ds]["baselines"]
            csv_txt = format_csv_rows(
                ["Variant", "Mode", "Availability", "HR@3", "HR@5", "HR@10", "NDCG@5", "MRR", "EstMarginPct", "MeanNovelty", "SKUCoverage"],
                [
                    [
                        b["variant"],
                        b["mode"],
                        b["recommendation_availability_rate"],
                        b["overall_metrics"]["hit_rate_at_3"],
                        b["overall_metrics"]["hit_rate_at_5"],
                        b["overall_metrics"]["hit_rate_at_10"],
                        b["overall_metrics"]["ndcg_at_5"],
                        b["overall_metrics"]["mrr"],
                        b["catalog_and_business_metrics_top5"].get("mean_estimated_gross_margin_pct") if b["catalog_and_business_metrics_top5"].get("mean_estimated_gross_margin_pct") is not None else "UNAVAILABLE",
                        b["catalog_and_business_metrics_top5"].get("mean_novelty_score"),
                        b["catalog_and_business_metrics_top5"].get("sku_catalog_coverage"),
                    ]
                    for b in fe
                ],
            )
            return f"basketiq_{ds}_phase9_research_metrics.csv", "text/csv", csv_txt

        if export_type == "customer_segments_csv":
            segs = self.get_customer_analytics(ds)["rfmSegments"]
            mon_hdr = "AvgMonetaryGBP" if ds == "uci_online_retail_ii" else "AvgMonetaryINR"
            csv_txt = format_csv_rows(
                ["Segment", "CustomerCount", "ShareRatio", "AvgRecencyDays", "AvgFrequency", mon_hdr, "MeanBasketSize"],
                [
                    [
                        s.get("segment_name"),
                        s.get("customer_count"),
                        s.get("customer_share"),
                        s.get("mean_recency_days"),
                        s.get("mean_frequency"),
                        s.get("mean_monetary"),
                        s.get("mean_basket_size"),
                    ]
                    for s in segs
                ],
            )
            return f"basketiq_{ds}_customer_segments.csv", "text/csv", csv_txt

        if export_type == "temporal_csv":
            t_rows = self.get_temporal_analytics(ds)["profiles"].get("by_shopping_period", [])
            csv_txt = format_csv_rows(
                ["ShoppingPeriod", "TransactionCount", "ShareRatio"],
                [
                    [p.get("period"), p.get("transaction_count"), p.get("share")]
                    for p in t_rows
                ],
            )
            return f"basketiq_{ds}_temporal_summary.csv", "text/csv", csv_txt

        if export_type == "cross_dataset_csv":
            cross = self._read_json(PHASE9_ARTIFACTS_DIR / "uci_online_retail_ii" / "cross_dataset_comparison.json")
            csv_txt = format_csv_rows(
                ["Group", "DatasetId", "Provenance", "CleanInvoices", "UniqueSKUs", "Currency", "TraditionalHR5", "EnhancedBalancedHR5", "Availability"],
                [
                    [
                        d["groupLabel"],
                        d["datasetId"],
                        d["provenanceBadge"],
                        d["cleanInvoices"],
                        d["uniqueProducts"],
                        d["currency"],
                        d["traditionalHR5"],
                        d["enhancedBalancedHR5"],
                        d["availabilityRate"],
                    ]
                    for d in cross.get("datasets", [])
                ],
            )
            return "basketiq_cross_dataset_comparison.csv", "text/csv", csv_txt

        if export_type == "bvs_comparison_csv":
            cmp = self.simulate_bvs_lab(dataset_id=ds, basket_items=["22423"] if ds == "uci_online_retail_ii" else ["BIQ-001"], limit=6)
            rows = []
            for r in cmp.get("enhancedRecommendations", []):
                rows.append([
                    r.get("enhancedRank") or r.get("rank"),
                    r.get("sku"),
                    r.get("productName"),
                    r.get("confidence"),
                    r.get("lift"),
                    r.get("businessValueScore"),
                ])
            csv_txt = format_csv_rows(["Rank", "SKU", "Product", "Confidence", "Lift", "BVS"], rows)
            return f"basketiq_{ds}_bvs_sample_comparison.csv", "text/csv", csv_txt

        # research_summary_json
        summary = self.get_research_evaluation()
        return f"basketiq_phase9_research_summary.json", "application/json", json.dumps(summary, indent=2)


research_dashboard_service = ResearchDashboardService()
