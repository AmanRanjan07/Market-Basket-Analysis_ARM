"""
Temporal Purchase Intelligence Engine (Phase 5).
Computes Asia/Kolkata temporal distributions, product/category temporal affinity ratios,
and context-specific Phase 4 association-rule metrics strictly on training transactions.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import pandas as pd

from .config import DEFAULT_PHASE4_ARTIFACT_ROOT, IntelligenceConfig, SHOPPING_PERIODS
from .loader import LoadedIntelligenceData


def compute_temporal_intelligence(
    data: LoadedIntelligenceData,
    config: IntelligenceConfig,
    phase4_artifact_root: Path = DEFAULT_PHASE4_ARTIFACT_ROOT,
) -> Dict[str, Any]:
    """
    Build:
      1. Temporal transaction summaries (DOW, hour, shopping period, weekday/weekend, monthly/quarterly/season).
      2. Temporal product & category affinity: context_prob / global_prob with min evidence thresholds.
      3. Context-specific Phase 4 association-rule metrics using exact context denominators N(T).
    """
    orders_df = data.orders_df
    items_df = data.items_df
    total_n = int(len(orders_df))

    if total_n == 0:
        return {
            "temporal_profiles": {"dataset_id": data.dataset_id, "total_training_transactions": 0},
            "temporal_product_affinity": {"contexts": {}, "entries": []},
            "temporal_rule_contexts": {"rules": []},
        }

    # Day of week, Hour, Period distributions
    dow_counts = orders_df["day_of_week"].dropna().astype(int).value_counts().sort_index()
    hour_counts = orders_df["hour_of_day"].dropna().astype(int).value_counts().sort_index()
    period_counts = orders_df["shopping_period"].dropna().value_counts()

    period_summary = []
    for p in SHOPPING_PERIODS:
        cnt = int(period_counts.get(p, 0))
        period_summary.append({
            "period": p,
            "transaction_count": cnt,
            "share": round(cnt / float(total_n), 4),
        })

    dow_summary = [
        {"day_of_week": int(d), "transaction_count": int(c), "share": round(int(c) / float(total_n), 4)}
        for d, c in dow_counts.items()
    ]
    hour_summary = [
        {"hour_of_day": int(h), "transaction_count": int(c), "share": round(int(c) / float(total_n), 4)}
        for h, c in hour_counts.items()
    ]

    monthly_summary: List[Dict[str, Any]] = []
    quarterly_summary: List[Dict[str, Any]] = []
    seasonal_summary: List[Dict[str, Any]] = []
    weekend_summary: Dict[str, Any] = {}

    if data.has_calendar_dates:
        wknd_cnt = int(orders_df["is_weekend"].astype(bool).sum())
        wkdy_cnt = total_n - wknd_cnt
        weekend_summary = {
            "weekday": {"transaction_count": wkdy_cnt, "share": round(wkdy_cnt / float(total_n), 4)},
            "weekend": {"transaction_count": wknd_cnt, "share": round(wknd_cnt / float(total_n), 4)},
        }

        orders_df["_ym"] = orders_df["derived_year"].astype(str) + "-" + orders_df["derived_month"].astype(int).map(lambda m: f"{m:02d}")
        for ym, grp in orders_df.groupby("_ym"):
            monthly_summary.append({
                "year_month": str(ym),
                "transaction_count": int(len(grp)),
                "avg_basket_size": round(float(grp["basket_size"].mean()), 4),
                "avg_order_value": round(float(grp["order_total"].mean()), 2) if data.has_monetary else None,
            })
        monthly_summary.sort(key=lambda x: x["year_month"])

        for q, grp in orders_df.groupby(["derived_year", "derived_quarter"]):
            quarterly_summary.append({
                "year_quarter": f"{int(q[0])}-Q{int(q[1])}",
                "transaction_count": int(len(grp)),
                "avg_basket_size": round(float(grp["basket_size"].mean()), 4),
                "avg_order_value": round(float(grp["order_total"].mean()), 2) if data.has_monetary else None,
            })

        for season, grp in orders_df.groupby("season"):
            seasonal_summary.append({
                "season": str(season),
                "transaction_count": int(len(grp)),
                "share": round(int(len(grp)) / float(total_n), 4),
                "avg_basket_size": round(float(grp["basket_size"].mean()), 4),
            })

    # Temporal Product Affinity across contexts
    global_prod_counts = items_df.groupby("canonical_product_id")["canonical_transaction_id"].nunique().to_dict()
    global_cat_counts = items_df.groupby("category_slug")["canonical_transaction_id"].nunique().to_dict()

    context_axes = [("period", "shopping_period"), ("day_of_week", "day_of_week")]
    if data.has_calendar_dates:
        context_axes.extend([
            ("weekend", "is_weekend"),
            ("season", "season"),
            ("quarter", "derived_quarter"),
            ("month", "derived_month"),
        ])

    prod_temporal_entries: List[Dict[str, Any]] = []
    cat_temporal_entries: List[Dict[str, Any]] = []

    for axis_name, col_name in context_axes:
        if col_name not in orders_df.columns:
            continue
        ctx_sizes = orders_df.groupby(col_name)["canonical_transaction_id"].nunique().to_dict()

        # Product counts per context
        p_ctx = (
            items_df.dropna(subset=[col_name])
            .groupby([col_name, "canonical_product_id"])["canonical_transaction_id"]
            .nunique()
            .reset_index(name="ctx_prod_count")
        )
        for _, r in p_ctx.iterrows():
            ctx_raw = r[col_name]
            ctx_val = ("WEEKEND" if bool(ctx_raw) else "WEEKDAY") if axis_name == "weekend" else str(ctx_raw)
            cpid = str(r["canonical_product_id"])
            ctx_n = int(ctx_sizes.get(ctx_raw, 0))
            cnt = int(r["ctx_prod_count"])
            g_cnt = int(global_prod_counts.get(cpid, 0))
            if ctx_n <= 0 or g_cnt <= 0:
                continue
            sufficient = (ctx_n >= config.min_context_transactions) and (cnt >= config.min_product_context_count)
            ctx_prob = cnt / float(ctx_n)
            glob_prob = g_cnt / float(total_n)
            ratio = ctx_prob / glob_prob if glob_prob > 0 else None
            prod_temporal_entries.append({
                "context_type": axis_name,
                "context_value": ctx_val,
                "canonical_product_id": cpid,
                "product_name": data.product_lookup.get(cpid, {}).get("product_name", cpid),
                "context_transaction_count": ctx_n,
                "product_context_count": cnt,
                "global_product_count": g_cnt,
                "context_probability": round(ctx_prob, 6),
                "global_probability": round(glob_prob, 6),
                "temporal_affinity_ratio": round(ratio, 6) if ratio is not None else None,
                "evidence_sufficient": sufficient,
            })

        # Category counts per context (distinct tx)
        c_ctx = (
            items_df.dropna(subset=[col_name])
            .groupby([col_name, "category_slug"])["canonical_transaction_id"]
            .nunique()
            .reset_index(name="ctx_cat_count")
        )
        for _, r in c_ctx.iterrows():
            ctx_raw = r[col_name]
            ctx_val = ("WEEKEND" if bool(ctx_raw) else "WEEKDAY") if axis_name == "weekend" else str(ctx_raw)
            slug = str(r["category_slug"])
            ctx_n = int(ctx_sizes.get(ctx_raw, 0))
            cnt = int(r["ctx_cat_count"])
            g_cnt = int(global_cat_counts.get(slug, 0))
            if ctx_n <= 0 or g_cnt <= 0:
                continue
            sufficient = (ctx_n >= config.min_context_transactions) and (cnt >= config.min_product_context_count)
            ctx_prob = cnt / float(ctx_n)
            glob_prob = g_cnt / float(total_n)
            ratio = ctx_prob / glob_prob if glob_prob > 0 else None
            cat_temporal_entries.append({
                "context_type": axis_name,
                "context_value": ctx_val,
                "category_slug": slug,
                "category_name": data.category_lookup.get(slug, slug),
                "context_transaction_count": ctx_n,
                "category_context_count": cnt,
                "global_category_count": g_cnt,
                "context_probability": round(ctx_prob, 6),
                "global_probability": round(glob_prob, 6),
                "temporal_affinity_ratio": round(ratio, 6) if ratio is not None else None,
                "evidence_sufficient": sufficient,
            })

    prod_temporal_entries.sort(
        key=lambda x: (
            not x["evidence_sufficient"],
            -(x["temporal_affinity_ratio"] or 0.0),
            -x["product_context_count"],
            x["canonical_product_id"],
        )
    )
    cat_temporal_entries.sort(
        key=lambda x: (
            not x["evidence_sufficient"],
            -(x["temporal_affinity_ratio"] or 0.0),
            x["category_slug"],
        )
    )

    # 3. Context-specific Phase 4 rule metrics (using existing fp_growth rules without modifying Phase 4 artifacts)
    rule_context_results: List[Dict[str, Any]] = []
    phase4_rules_path = Path(phase4_artifact_root) / data.dataset_id / "fp_growth" / "association_rules.json"
    if phase4_rules_path.exists():
        rules_doc = json.loads(phase4_rules_path.read_text(encoding="utf-8"))
        phase4_rules = rules_doc.get("rules", [])
        if phase4_rules:
            # Build vertical TID-sets per context over training transactions
            tx_to_items: Dict[str, frozenset] = {
                str(tx): frozenset(grp["canonical_product_id"].astype(str))
                for tx, grp in items_df.groupby("canonical_transaction_id")
            }
            ctx_tx_groups: Dict[str, List[str]] = {}
            for p in ("MORNING", "AFTERNOON", "EVENING", "NIGHT"):
                tids = orders_df[orders_df["shopping_period"] == p]["canonical_transaction_id"].astype(str).tolist()
                if tids:
                    ctx_tx_groups[f"period:{p}"] = tids
            if data.has_calendar_dates:
                ctx_tx_groups["weekend:WEEKDAY"] = orders_df[~orders_df["is_weekend"].astype(bool)]["canonical_transaction_id"].astype(str).tolist()
                ctx_tx_groups["weekend:WEEKEND"] = orders_df[orders_df["is_weekend"].astype(bool)]["canonical_transaction_id"].astype(str).tolist()

            for ctx_key, ctx_tx_ids in sorted(ctx_tx_groups.items()):
                n_ctx = len(ctx_tx_ids)
                if n_ctx < config.min_context_transactions:
                    continue
                ctx_item_sets = [tx_to_items.get(tid, frozenset()) for tid in ctx_tx_ids]
                for rule in phase4_rules:
                    ant = frozenset(rule["antecedent"])
                    cons = frozenset(rule["consequent"])
                    ant_cnt = sum(1 for b in ctx_item_sets if ant.issubset(b))
                    if ant_cnt == 0:
                        continue
                    cons_cnt = sum(1 for b in ctx_item_sets if cons.issubset(b))
                    comb_cnt = sum(1 for b in ctx_item_sets if ant.issubset(b) and cons.issubset(b))
                    if comb_cnt < config.min_rule_context_combined_count or cons_cnt == 0:
                        continue

                    c_supp = comb_cnt / float(n_ctx)
                    c_conf = comb_cnt / float(ant_cnt)
                    c_cons_supp = cons_cnt / float(n_ctx)
                    c_lift = c_conf / c_cons_supp if c_cons_supp > 0 else None

                    rule_context_results.append({
                        "rule_id": rule["rule_id"],
                        "context_key": ctx_key,
                        "antecedent_names": rule.get("antecedent_names", rule["antecedent"]),
                        "consequent_names": rule.get("consequent_names", rule["consequent"]),
                        "context_transaction_count": n_ctx,
                        "context_antecedent_count": ant_cnt,
                        "context_consequent_count": cons_cnt,
                        "context_combined_count": comb_cnt,
                        "context_support": round(c_supp, 6),
                        "context_confidence": round(c_conf, 6),
                        "context_lift": round(c_lift, 6) if c_lift is not None else None,
                        "global_support": round(float(rule["support"]), 6),
                        "global_confidence": round(float(rule["confidence"]), 6),
                        "global_lift": round(float(rule["lift"]), 6),
                        "lift_delta_vs_global": round((c_lift - float(rule["lift"])), 6) if c_lift is not None else None,
                        "evidence_sufficient": True,
                    })

            rule_context_results.sort(
                key=lambda r: (-(r["context_lift"] or 0.0), -r["context_combined_count"], r["rule_id"], r["context_key"])
            )

    temporal_profiles = {
        "dataset_id": data.dataset_id,
        "is_synthetic": data.is_synthetic,
        "has_calendar_dates": data.has_calendar_dates,
        "timezone_policy": "Asia/Kolkata" if data.has_calendar_dates else "RELATIVE_ONLY_NO_CALENDAR",
        "seasonal_assumption_note": (
            "Meteorological seasons (Winter Dec-Feb, Summer Mar-May, Monsoon Jun-Sep, Post-Monsoon Oct-Nov); synthetic generator encoded time-of-day context effects rather than festival spikes."
            if data.has_calendar_dates
            else "Calendar dates unavailable in legacy source dataset; monthly/seasonal summaries omitted."
        ),
        "total_training_transactions": total_n,
        "period_boundaries": {
            "EARLY_MORNING": "00:00-05:59",
            "MORNING": "06:00-11:59",
            "AFTERNOON": "12:00-16:59",
            "EVENING": "17:00-20:59",
            "NIGHT": "21:00-23:59",
        },
        "by_day_of_week": dow_summary,
        "by_hour_of_day": hour_summary,
        "by_shopping_period": period_summary,
        "weekend_vs_weekday": weekend_summary,
        "by_month": monthly_summary,
        "by_quarter": quarterly_summary,
        "by_season": seasonal_summary,
    }

    return {
        "temporal_profiles": temporal_profiles,
        "temporal_product_affinity": {
            "dataset_id": data.dataset_id,
            "min_context_transactions": config.min_context_transactions,
            "min_product_context_count": config.min_product_context_count,
            "product_affinities": prod_temporal_entries,
            "category_affinities": cat_temporal_entries,
        },
        "temporal_rule_contexts": {
            "dataset_id": data.dataset_id,
            "min_rule_context_combined_count": config.min_rule_context_combined_count,
            "global_rules_preserved": True,
            "context_rules_count": len(rule_context_results),
            "rules": rule_context_results,
        },
    }
