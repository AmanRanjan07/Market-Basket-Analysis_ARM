"""Phase 9.1 Training-Only Mining (FP-Growth & ECLAT), Customer/Temporal Intelligence & BVS Setup for UCI Online Retail II."""

from __future__ import annotations

import hashlib
import json
import math
import time
import tracemalloc
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional, Tuple

import numpy as np
import pandas as pd

from enhanced_mba.config import EnhancedMBAConfig
from enhanced_mba.novelty import fit_novelty_catalog
from enhanced_mba.stability import compute_rule_stability_from_windows
from enhanced_mba.normalization import fit_minmax_params
from intelligence.clustering import fit_kmeans_segmentation
from intelligence.config import IntelligenceConfig
from intelligence.customer_profiles import build_customer_profiles
from intelligence.loader import LoadedIntelligenceData
from intelligence.rfm import compute_rfm_and_segments
from intelligence.temporal import compute_temporal_intelligence
from mining.association_rules import generate_association_rules
from mining.config import MiningConfig
from mining.eclat import mine_frequent_itemsets_eclat
from mining.encoding import encode_transactions
from mining.fp_growth import mine_frequent_itemsets_fpgrowth

from .config import (
    DATA_PROCESSED_DIR,
    DATASET_ID,
    PHASE4_EXT_DIR,
    PHASE5_EXT_DIR,
    PHASE6_EXT_DIR,
    PHASE9_EXT_DIR,
)


def _save_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _mine_and_benchmark_pair(
    baskets: List[Tuple[str, ...]],
    min_support: float,
    product_meta: Dict[str, Dict[str, Any]],
    provenance: Dict[str, Any],
    repetitions: int = 2,
) -> Dict[str, Any]:
    cfg_fp = MiningConfig(
        algorithm="fp_growth",
        min_support=min_support,
        min_confidence=0.20,
        min_lift=1.0,
        max_itemset_length=3,
        max_itemsets_returned=5000,
        max_rules_returned=5000,
    )
    cfg_ec = MiningConfig(
        algorithm="eclat",
        min_support=min_support,
        min_confidence=0.20,
        min_lift=1.0,
        max_itemset_length=3,
        max_itemsets_returned=5000,
        max_rules_returned=5000,
    )

    t_enc = time.perf_counter()
    enc = encode_transactions(baskets)
    enc_sec = round(time.perf_counter() - t_enc, 4)

    fp_times: List[float] = []
    ec_times: List[float] = []
    fp_mem_kb = 0.0
    ec_mem_kb = 0.0
    fp_items: List[Dict[str, Any]] = []
    ec_items: List[Dict[str, Any]] = []
    fp_counts: Dict[FrozenSet[str], int] = {}
    ec_counts: Dict[FrozenSet[str], int] = {}
    fp_diag: Dict[str, Any] = {}
    ec_diag: Dict[str, Any] = {}

    for rep in range(max(1, repetitions)):
        tracemalloc.start()
        t0 = time.perf_counter()
        fp_items, fp_counts, fp_diag = mine_frequent_itemsets_fpgrowth(baskets, cfg_fp, encoded=enc)
        fp_times.append(time.perf_counter() - t0)
        _, pk = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        fp_mem_kb = max(fp_mem_kb, round(pk / 1024.0, 2))

        tracemalloc.start()
        t1 = time.perf_counter()
        ec_items, ec_counts, ec_diag = mine_frequent_itemsets_eclat(baskets, cfg_ec, encoded=enc)
        ec_times.append(time.perf_counter() - t1)
        _, pk2 = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        ec_mem_kb = max(ec_mem_kb, round(pk2 / 1024.0, 2))

    # Generate rules
    t_r0 = time.perf_counter()
    fp_rules, fp_rdiag = generate_association_rules(
        fp_counts, len(baskets), cfg_fp, product_metadata=product_meta, provenance=provenance
    )
    fp_rule_sec = round(time.perf_counter() - t_r0, 4)

    t_r1 = time.perf_counter()
    ec_rules, ec_rdiag = generate_association_rules(
        ec_counts, len(baskets), cfg_ec, product_metadata=product_meta, provenance=provenance
    )
    ec_rule_sec = round(time.perf_counter() - t_r1, 4)

    # Check exact parity across itemsets, support counts, and rules
    fp_set = {frozenset(it["items"]): int(it["support_count"]) for it in fp_items}
    ec_set = {frozenset(it["items"]): int(it["support_count"]) for it in ec_items}
    itemset_parity = fp_set == ec_set

    fp_rset = {(tuple(r["antecedent"]), tuple(r["consequent"])): round(float(r["confidence"]), 6) for r in fp_rules}
    ec_rset = {(tuple(r["antecedent"]), tuple(r["consequent"])): round(float(r["confidence"]), 6) for r in ec_rules}
    rule_parity = fp_rset == ec_rset

    fp_len_counts = Counter(int(it["length"]) for it in fp_items)
    ec_len_counts = Counter(int(it["length"]) for it in ec_items)
    unique_rule_skus = {x for r in fp_rules for x in (r["antecedent"] + r["consequent"])}

    return {
        "min_support": min_support,
        "fp_items": fp_items,
        "ec_items": ec_items,
        "fp_rules": fp_rules,
        "ec_rules": ec_rules,
        "comparison": {
            "schema_version": "9.1.0",
            "dataset_id": DATASET_ID,
            "encoding_sec": enc_sec,
            "fp_growth": {
                "algorithm": "fp_growth",
                "total_training_transactions": len(baskets),
                "min_support": min_support,
                "min_confidence": 0.20,
                "min_lift": 1.0,
                "max_itemset_length": 3,
                "frequent_itemset_count": len(fp_items),
                "frequent_itemsets_by_length": {str(k): int(v) for k, v in sorted(fp_len_counts.items())},
                "association_rule_count": len(fp_rules),
                "unique_products_in_rules": len(unique_rule_skus),
                "encoding_duration_median_sec": enc_sec,
                "mining_duration_median_sec": round(float(np.median(fp_times)), 4),
                "rule_generation_duration_median_sec": fp_rule_sec,
                "total_duration_median_sec": round(enc_sec + float(np.median(fp_times)) + fp_rule_sec, 4),
                "peak_memory_kb": fp_mem_kb,
                "diagnostics": fp_diag,
            },
            "eclat": {
                "algorithm": "eclat",
                "total_training_transactions": len(baskets),
                "min_support": min_support,
                "min_confidence": 0.20,
                "min_lift": 1.0,
                "max_itemset_length": 3,
                "frequent_itemset_count": len(ec_items),
                "frequent_itemsets_by_length": {str(k): int(v) for k, v in sorted(ec_len_counts.items())},
                "association_rule_count": len(ec_rules),
                "unique_products_in_rules": len(unique_rule_skus),
                "encoding_duration_median_sec": enc_sec,
                "mining_duration_median_sec": round(float(np.median(ec_times)), 4),
                "rule_generation_duration_median_sec": ec_rule_sec,
                "total_duration_median_sec": round(enc_sec + float(np.median(ec_times)) + ec_rule_sec, 4),
                "peak_memory_kb": ec_mem_kb,
                "diagnostics": ec_diag,
            },
            "parity": {
                "fp_growth_itemset_count": len(fp_items),
                "eclat_itemset_count": len(ec_items),
                "fp_growth_rule_count": len(fp_rules),
                "eclat_rule_count": len(ec_rules),
                "itemset_parity_passed": itemset_parity,
                "rule_parity_passed": rule_parity,
                "parity_passed": bool(itemset_parity and rule_parity),
                "truncated": bool(fp_diag.get("truncated") or fp_rdiag.get("rules_truncated")),
            },
        },
    }


def run_uci_training_models() -> Dict[str, Any]:
    split = json.loads((DATA_PROCESSED_DIR / "split_manifest.json").read_text(encoding="utf-8"))
    dq = json.loads((DATA_PROCESSED_DIR / "data_quality_report.json").read_text(encoding="utf-8"))
    train_ids = set(split["train_transaction_ids"])
    test_ids = set(split["test_transaction_ids"])
    assert not (train_ids & test_ids)

    tx_df = pd.read_csv(
        DATA_PROCESSED_DIR / "cleaned_transactions.csv",
        dtype={"canonical_transaction_id": str, "canonical_product_id": str, "canonical_customer_id": str},
    )
    train_df = tx_df[tx_df["canonical_transaction_id"].isin(train_ids)].copy()
    train_df["canonical_customer_id"] = train_df["canonical_customer_id"].fillna("").astype(str)

    # Product metadata dictionary (never assigns fake category or BasketIQ links)
    prod_df = pd.read_csv(DATA_PROCESSED_DIR / "product_catalogue.csv")
    product_meta: Dict[str, Dict[str, Any]] = {}
    for _, pr in prod_df.iterrows():
        cid = str(pr["canonical_product_id"])
        product_meta[cid] = {
            "product_name": str(pr["product_name"]),
            "stock_code": str(pr["stock_code"]),
            "price_gbp": float(pr["median_price_gbp"]),
            "currency": "GBP",
            "category_slug": None,
        }

    # Construct ordered unique training baskets
    train_baskets_series = (
        train_df.groupby("canonical_transaction_id", sort=False)["canonical_product_id"]
        .apply(lambda s: tuple(sorted(set(s))))
    )
    ordered_tx_ids = sorted(train_ids)
    # Chronological transaction order from clean_df
    tx_ts_order = (
        train_df.groupby("canonical_transaction_id")["transaction_timestamp"]
        .min()
        .reset_index()
        .sort_values(["transaction_timestamp", "canonical_transaction_id"])
    )
    ordered_tx_ids = tx_ts_order["canonical_transaction_id"].tolist()
    baskets_map = train_baskets_series.to_dict()
    ordered_baskets = [baskets_map[tid] for tid in ordered_tx_ids]

    prov = dq["provenance"]

    # --- 1. Phase 4 Genuine FP-Growth & ECLAT Mining (0.02 & 0.015) + Sensitivity ---
    res_02 = _mine_and_benchmark_pair(ordered_baskets, 0.02, product_meta, prov, repetitions=2)
    res_015 = _mine_and_benchmark_pair(ordered_baskets, 0.015, product_meta, prov, repetitions=2)

    # Sensitivity grid strictly on training data across supports [0.05, 0.03, 0.02, 0.015] x conf [0.2, 0.3, 0.5]
    enc = encode_transactions(ordered_baskets)
    thresh_results = []
    for supp in (0.05, 0.03, 0.02, 0.015):
        cfg_t = MiningConfig(algorithm="eclat", min_support=supp, min_confidence=0.2, min_lift=1.0, max_itemset_length=3, max_itemsets_returned=5000, max_rules_returned=5000)
        t_m0 = time.perf_counter()
        its, cnts, _ = mine_frequent_itemsets_eclat(ordered_baskets, cfg_t, encoded=enc)
        m_sec = round(time.perf_counter() - t_m0, 4)
        for conf in (0.2, 0.3, 0.5):
            cfg_c = MiningConfig(algorithm="eclat", min_support=supp, min_confidence=conf, min_lift=1.0, max_itemset_length=3, max_itemsets_returned=5000, max_rules_returned=5000)
            r_list, _ = generate_association_rules(cnts, len(ordered_baskets), cfg_c, product_metadata=product_meta, provenance=prov)
            u_skus = {x for r in r_list for x in (r["antecedent"] + r["consequent"])}
            ants_sets = [frozenset(r["antecedent"]) for r in r_list]
            cov_tx = sum(1 for b in ordered_baskets if any(a.issubset(b) for a in ants_sets)) if ants_sets else 0
            thresh_results.append({
                "min_support": supp,
                "min_confidence": conf,
                "min_lift": 1.0,
                "frequent_itemset_count": len(its),
                "association_rule_count": len(r_list),
                "unique_products_in_rules": len(u_skus),
                "product_coverage_ratio": round(len(u_skus) / float(len(product_meta)), 4),
                "transaction_rule_coverage_ratio": round(cov_tx / float(len(ordered_baskets)), 4),
                "mining_duration_sec": m_sec,
            })

    # Persist Phase 4 external artifacts (0.02 as primary view + 0.015 secondary)
    for algo_name, items_key, rules_key in (
        ("fp_growth", "fp_items", "fp_rules"),
        ("eclat", "ec_items", "ec_rules"),
    ):
        _save_json(PHASE4_EXT_DIR / algo_name / "frequent_itemsets.json", {
            "schema_version": "9.1.0",
            "dataset_id": DATASET_ID,
            "algorithm": algo_name,
            "total_training_transactions": len(ordered_baskets),
            "itemsets": res_02[items_key],
        })
        _save_json(PHASE4_EXT_DIR / algo_name / "association_rules.json", {
            "schema_version": "9.1.0",
            "dataset_id": DATASET_ID,
            "algorithm": algo_name,
            "total_training_transactions": len(ordered_baskets),
            "rules": res_02[rules_key],
        })
        _save_json(PHASE4_EXT_DIR / algo_name / "model_metadata.json", {
            "dataset_id": DATASET_ID,
            "algorithm": algo_name,
            "min_support": 0.02,
            "training_split_hash": split["training_split_hash"],
            "test_transactions_excluded": len(test_ids),
        })

    _save_json(PHASE4_EXT_DIR / "algorithm_comparison.json", res_02["comparison"])
    _save_json(PHASE4_EXT_DIR / "algorithm_comparison_0_015.json", res_015["comparison"])
    _save_json(PHASE4_EXT_DIR / "min_support_0_015" / "fp_growth" / "association_rules.json", {
        "schema_version": "9.1.0",
        "dataset_id": DATASET_ID,
        "algorithm": "fp_growth",
        "min_support": 0.015,
        "rules": res_015["fp_rules"],
    })
    _save_json(PHASE4_EXT_DIR / "threshold_analysis.json", {
        "dataset_id": DATASET_ID,
        "total_training_transactions": len(ordered_baskets),
        "distinct_products": len(product_meta),
        "provenance": prov,
        "results": thresh_results,
    })

    # --- 2 & 3. Helper constructing exact LoadedIntelligenceData schema ---
    def _build_intel_data(sub_df: pd.DataFrame, n_unique_cust: int) -> LoadedIntelligenceData:
        work = sub_df.copy()
        work["source_dataset"] = DATASET_ID
        work["category_slug"] = "uncategorized"
        work["category_name"] = "Uncategorized (No UCI Taxonomy)"
        work["line_total"] = work["line_revenue_gbp"]
        work["unit_price"] = work["unit_price_gbp"]
        ts = pd.to_datetime(work["transaction_timestamp"], errors="coerce", utc=True)
        work["_ts_utc"] = ts
        work["derived_date"] = ts.dt.strftime("%Y-%m-%d")
        work["derived_month"] = ts.dt.month.astype(int)
        work["derived_quarter"] = ts.dt.quarter.astype(int)
        work["derived_year"] = ts.dt.year.astype(int)
        work["day_of_week"] = work["day_of_week"].astype(int)
        work["hour_of_day"] = work["hour_of_day"].astype(int)
        work["is_weekend"] = work["day_of_week"].isin([5, 6])
        work["season"] = work["derived_month"].map(
            lambda m: "WINTER" if m in (12, 1, 2) else ("SPRING" if m in (3, 4, 5) else ("SUMMER" if m in (6, 7, 8) else "AUTUMN"))
        )
        work["order_sequence"] = 0
        work["days_since_prior_order"] = np.nan

        orders_df = (
            work.groupby("canonical_transaction_id", as_index=False)
            .agg(
                canonical_customer_id=("canonical_customer_id", "first"),
                source_dataset=("source_dataset", "first"),
                basket_size=("canonical_product_id", "nunique"),
                total_units=("quantity", "sum"),
                distinct_categories=("category_slug", "nunique"),
                order_sequence=("order_sequence", "first"),
                day_of_week=("day_of_week", "first"),
                hour_of_day=("hour_of_day", "first"),
                days_since_prior_order=("days_since_prior_order", "first"),
                shopping_period=("shopping_period", "first"),
                is_weekend=("is_weekend", "first"),
                derived_date=("derived_date", "first"),
                derived_month=("derived_month", "first"),
                derived_quarter=("derived_quarter", "first"),
                derived_year=("derived_year", "first"),
                season=("season", "first"),
                _ts_utc=("_ts_utc", "first"),
                transaction_timestamp=("transaction_timestamp", "first"),
                order_total=("line_total", "sum"),
            )
        )
        return LoadedIntelligenceData(
            dataset_id=DATASET_ID,
            provenance=prov,
            is_synthetic=False,
            has_calendar_dates=True,
            has_monetary=True,
            rfm_capability="FULL_RFM",
            split_strategy=split["split_strategy"],
            training_cutoff_timestamp=split["train_max_timestamp"],
            input_dataset_hash=dq["raw_counts"]["raw_workbook_sha256"],
            training_split_hash=split["training_split_hash"],
            total_training_transactions=int(len(orders_df)),
            total_training_customers=n_unique_cust,
            test_transactions_excluded=len(test_ids),
            items_df=work,
            orders_df=orders_df,
            product_lookup={
                cid: {"product_name": m["product_name"], "category_slug": None, "category_name": None}
                for cid, m in product_meta.items()
            },
            category_lookup={},
        )

    # --- 2. Phase 5 Customer Intelligence (Strict Identified Customers Only) ---
    cust_train_df = train_df[train_df["has_customer_id"] & (train_df["canonical_customer_id"] != "")].copy()
    n_id_custs = int(cust_train_df["canonical_customer_id"].nunique())
    intel_cust_data = _build_intel_data(cust_train_df, n_id_custs)

    intel_cfg = IntelligenceConfig(dataset_id=DATASET_ID, k_min=2, k_max=8, random_state=42)
    profiles_payload = build_customer_profiles(intel_cust_data, intel_cfg)
    rfm_payload = compute_rfm_and_segments(profiles_payload, intel_cfg)
    km_payload = fit_kmeans_segmentation(profiles_payload, intel_cust_data.items_df, intel_cfg)

    # Customer product affinity & segment product penetration (explicitly NO category affinity since UCI has no categories)
    cust_prod_counts = (
        intel_cust_data.items_df.groupby(["canonical_customer_id", "canonical_product_id"], as_index=False)
        .agg(order_count=("canonical_transaction_id", "nunique"))
    )
    cust_tot_orders = {p["canonical_customer_id"]: p["total_orders"] for p in profiles_payload["profiles"]}
    cust_prod_aff_map: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for _, row in cust_prod_counts.iterrows():
        cid = str(row["canonical_customer_id"])
        pid = str(row["canonical_product_id"])
        n_o = int(cust_tot_orders.get(cid, 1))
        oc = int(row["order_count"])
        cust_prod_aff_map[cid].append({
            "canonical_product_id": pid,
            "product_order_count": oc,
            "affinity_score": round(oc / float(max(1, n_o)), 6),
        })

    seg_by_cid = {r["canonical_customer_id"]: r["rfm_segment"] for r in rfm_payload["rfm_records"]}
    cust_items_seg = intel_cust_data.items_df[intel_cust_data.items_df["canonical_customer_id"].isin(seg_by_cid)].copy()
    cust_items_seg["rfm_segment"] = cust_items_seg["canonical_customer_id"].map(seg_by_cid)
    seg_aff_out: Dict[str, Any] = {}
    for seg_name, grp in cust_items_seg.groupby("rfm_segment"):
        n_seg_cust = sum(1 for v in seg_by_cid.values() if v == seg_name)
        top_prods = grp.groupby("canonical_product_id")["canonical_customer_id"].nunique().sort_values(ascending=False).head(25)
        seg_aff_out[seg_name] = {
            "customer_count": n_seg_cust,
            "product_penetration": {
                str(pid): round(int(cnt) / float(max(1, n_seg_cust)), 4)
                for pid, cnt in top_prods.items()
            },
        }

    # --- 3. Phase 5 Temporal Intelligence across ALL 31,612 Training Invoices (UK local time) ---
    intel_temp_data = _build_intel_data(train_df, len(cust_tot_orders))
    all_orders = intel_temp_data.orders_df
    all_items = intel_temp_data.items_df
    # Build temporal intelligence directly reusing phase4_ext_dir for rule contexts
    temp_out = compute_temporal_intelligence(intel_temp_data, intel_cfg, phase4_artifact_root=PHASE4_EXT_DIR.parent)
    temp_out["temporal_profiles"]["timezone_policy"] = "UK retailer naive local timestamps (Europe/London context; never Asia/Kolkata)"
    temp_out["temporal_profiles"]["seasonal_assumption_note"] = (
        "Real-world UK e-commerce transaction span (Dec 2009–Sep 2011 training split); currency strictly preserved in GBP."
    )

    # Save Phase 5 artifacts
    _save_json(PHASE5_EXT_DIR / "model_metadata.json", {
        "schema_version": "9.1.0",
        "dataset_id": DATASET_ID,
        "is_synthetic": False,
        "rfm_capability": "FULL_RFM",
        "has_calendar_dates": True,
        "has_monetary": True,
        "currency": "GBP",
        "category_status": "UNAVAILABLE (UCI dataset has no category labels; omitted safely)",
        "timezone_policy": "UK retailer local timestamps (Europe/London business context)",
        "total_training_transactions": len(ordered_baskets),
        "identified_rfm_training_customers": len(cust_tot_orders),
        "total_training_customers": len(cust_tot_orders),
        "missing_customer_training_invoices": int((~all_orders["canonical_customer_id"].astype(bool)).sum()),
        "rfm_segment_count": len(rfm_payload["segment_summary"]),
        "selected_kmeans_k": km_payload.get("selected_k"),
        "training_split_hash": split["training_split_hash"],
        "missing_feature_limitations": [
            "Genuine product categories absent in UCI Online Retail II (category affinity omitted cleanly).",
            f"{int((~all_orders['canonical_customer_id'].astype(bool)).sum())} training invoices missing Customer ID were excluded from RFM/K-Means while retained for aggregate mining & temporal profiles.",
            "Wholesale acquisition costs absent (profitability P unavailable in Phase 6 BVS).",
        ],
    })
    _save_json(PHASE5_EXT_DIR / "customer_profiles.json", profiles_payload)
    _save_json(PHASE5_EXT_DIR / "rfm_segments.json", {
        "dataset_id": DATASET_ID,
        "rfm_capability": "FULL_RFM",
        "currency": "GBP",
        "eligible_customers": rfm_payload["eligible_customers"],
        "distributions": rfm_payload["distributions"],
        "segment_summary": rfm_payload["segment_summary"],
    })
    pd.DataFrame(rfm_payload["rfm_records"]).to_csv(PHASE5_EXT_DIR / "rfm_features.csv", index=False)
    _save_json(PHASE5_EXT_DIR / "clustering_evaluation.json", {
        "dataset_id": DATASET_ID,
        "selected_k": km_payload.get("selected_k"),
        "selection_metrics": next((e for e in km_payload.get("evaluations", []) if e["k"] == km_payload.get("selected_k")), {}),
        "evaluations": km_payload.get("evaluations", []),
        "quality_caveat": (
            f"Silhouette = {next((e['silhouette_score'] for e in km_payload.get('evaluations', []) if e['k'] == km_payload.get('selected_k')), 0.0):.4f} "
            "(real UK B2B/B2C wholesale-gift spend/frequency varies along continuous power-law distributions; retain RFM tiers alongside clusters)."
        ),
    })
    _save_json(PHASE5_EXT_DIR / "cluster_profiles.json", {
        "dataset_id": DATASET_ID,
        "selected_k": km_payload.get("selected_k"),
        "cluster_profiles": km_payload.get("cluster_profiles", []),
    })
    _save_json(PHASE5_EXT_DIR / "cluster_assignments.json", {
        "dataset_id": DATASET_ID,
        "assignments": km_payload.get("assignments", []),
    })
    _save_json(PHASE5_EXT_DIR / "segment_product_affinity.json", {
        "dataset_id": DATASET_ID,
        "rfm_segments": seg_aff_out,
    })
    _save_json(PHASE5_EXT_DIR / "customer_product_affinity.json", {
        "dataset_id": DATASET_ID,
        "by_customer": cust_prod_aff_map,
    })
    _save_json(PHASE5_EXT_DIR / "temporal_profiles.json", temp_out["temporal_profiles"])
    _save_json(PHASE5_EXT_DIR / "temporal_product_affinity.json", temp_out["temporal_product_affinity"])
    _save_json(PHASE5_EXT_DIR / "temporal_rule_contexts.json", temp_out["temporal_rule_contexts"])

    # --- 4. Phase 6 Enhanced MBA Training-Only Artifacts (Stability, Novelty, NormBounds, P=UNAVAILABLE) ---
    n_win = 4
    w_size = max(1, len(ordered_baskets) // n_win)
    win_baskets = [
        [frozenset(b) for b in ordered_baskets[i * w_size: (i + 1) * w_size if i < n_win - 1 else len(ordered_baskets)]]
        for i in range(n_win)
    ]
    stab_02 = compute_rule_stability_from_windows(win_baskets, res_02["fp_rules"], min_window_ant_count=5, min_supported_windows=2)
    stab_015 = compute_rule_stability_from_windows(win_baskets, res_015["fp_rules"], min_window_ant_count=5, min_supported_windows=2)

    all_rules = res_02["fp_rules"] + res_015["fp_rules"]
    cfg_p6 = EnhancedMBAConfig(dataset_id=DATASET_ID)
    norm_params = {
        "dataset_id": DATASET_ID,
        "confidence": fit_minmax_params([float(r["confidence"]) for r in all_rules]),
        "lift": fit_minmax_params([max(0.0, float(r["lift"]) - 1.0) for r in all_rules], use_log1p=True, upper_percentile=95.0),
        "support": fit_minmax_params([float(r["support"]) for r in all_rules], use_log1p=True),
        "profitability": {"available": False, "reason": "UNAVAILABLE (UCI has GBP unit prices only; zero genuine cost data)."},
    }
    novelty_cat = fit_novelty_catalog(
        all_items,
        total_transactions=len(ordered_baskets),
        catalogue_product_ids=sorted(product_meta.keys()),
        config=cfg_p6,
    )

    _save_json(PHASE6_EXT_DIR / "rule_stability_0_02.json", stab_02)
    _save_json(PHASE6_EXT_DIR / "rule_stability_0_015.json", stab_015)
    _save_json(PHASE6_EXT_DIR / "normalization_parameters.json", norm_params)
    _save_json(PHASE6_EXT_DIR / "novelty_catalog.json", novelty_cat)

    # Global training popularity for cold-start popularity baseline
    pop_counts = Counter(pid for b in ordered_baskets for pid in b)
    top_pop = [
        {
            "canonicalProductId": pid,
            "sku": product_meta[pid]["stock_code"],
            "productName": product_meta[pid]["product_name"],
            "orderCount": cnt,
            "support": round(cnt / float(len(ordered_baskets)), 6),
        }
        for pid, cnt in pop_counts.most_common(50)
    ]
    _save_json(PHASE6_EXT_DIR / "global_popularity.json", top_pop)

    summary = {
        "dataset_id": DATASET_ID,
        "training_baskets": len(ordered_baskets),
        "mining_0_02": res_02["comparison"],
        "mining_0_015": res_015["comparison"],
        "rfm_eligible_customers": rfm_payload["eligible_customers"],
        "selected_kmeans_k": km_payload.get("selected_k"),
        "silhouette": next((e["silhouette_score"] for e in km_payload.get("evaluations", []) if e["k"] == km_payload.get("selected_k")), None),
        "stability_02_supported": sum(1 for v in stab_02.values() if v.get("available")),
        "stability_015_supported": sum(1 for v in stab_015.values() if v.get("available")),
    }
    _save_json(PHASE6_EXT_DIR / "training_summary.json", summary)
    return summary


if __name__ == "__main__":
    out = run_uci_training_models()
    print(json.dumps({
        "training_baskets": out["training_baskets"],
        "fp_02": {k: out["mining_0_02"]["fp_growth"][k] for k in ("frequent_itemset_count", "association_rule_count", "total_duration_median_sec", "peak_memory_kb")},
        "ec_02": {k: out["mining_0_02"]["eclat"][k] for k in ("frequent_itemset_count", "association_rule_count", "total_duration_median_sec", "peak_memory_kb")},
        "parity_02": out["mining_0_02"]["parity"]["parity_passed"],
        "fp_015_rules": out["mining_0_015"]["fp_growth"]["association_rule_count"],
        "parity_015": out["mining_0_015"]["parity"]["parity_passed"],
        "rfm_customers": out["rfm_eligible_customers"],
        "kmeans_k": out["selected_kmeans_k"],
        "silhouette": out["silhouette"],
    }, indent=2))
