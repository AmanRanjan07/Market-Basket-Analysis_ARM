"""
Customer Behavioural Profile Engine (Phase 5).
Computes vectorized per-customer activity, spending, product/category diversity,
repeat ratio, interpurchase interval, and temporal preferences strictly on training history.
"""

import math
from typing import Any, Dict, List
import pandas as pd

from .config import IntelligenceConfig
from .loader import LoadedIntelligenceData


def _shannon_normalized_entropy(counts: List[int]) -> float:
    total = sum(counts)
    k = len(counts)
    if total <= 0 or k <= 1:
        return 0.0
    entropy = 0.0
    for c in counts:
        if c > 0:
            p = c / float(total)
            entropy -= p * math.log(p)
    return round(entropy / math.log(k), 6)


def build_customer_profiles(
    data: LoadedIntelligenceData,
    config: IntelligenceConfig,
) -> Dict[str, Any]:
    """
    Build deterministic pseudonymous behavioural profiles for all customers in `data`.
    Unavailable attributes remain None rather than fabricated.
    """
    orders_df = data.orders_df
    items_df = data.items_df
    if orders_df.empty:
        return {
            "dataset_id": data.dataset_id,
            "is_synthetic": data.is_synthetic,
            "rfm_capability": data.rfm_capability,
            "total_customers": 0,
            "history_tiers": {"NO_HISTORY": 0, "LIMITED_HISTORY": 0, "ESTABLISHED_HISTORY": 0},
            "summary": {},
            "profiles": [],
        }

    ref_ts = pd.to_datetime(data.training_cutoff_timestamp, utc=True) if data.has_calendar_dates and data.training_cutoff_timestamp else None

    # Pre-aggregate item-level metrics per customer
    cust_item_stats = items_df.groupby("canonical_customer_id").agg(
        total_item_lines=("canonical_product_id", "count"),
        distinct_products=("canonical_product_id", "nunique"),
        distinct_categories=("category_slug", "nunique"),
    )

    # Product repeat counts: distinct orders per (customer, product)
    prod_order_counts = (
        items_df.groupby(["canonical_customer_id", "canonical_product_id"])["canonical_transaction_id"]
        .nunique()
        .reset_index(name="order_cnt")
    )
    prod_qty_sums = (
        items_df.groupby(["canonical_customer_id", "canonical_product_id"])["quantity"]
        .sum()
        .reset_index(name="qty_sum")
    )
    prod_merged = prod_order_counts.merge(prod_qty_sums, on=["canonical_customer_id", "canonical_product_id"])

    # Category basket hits: count each category at most once per order
    cat_order_counts = (
        items_df.groupby(["canonical_customer_id", "category_slug"])["canonical_transaction_id"]
        .nunique()
        .reset_index(name="cat_order_cnt")
    )

    prod_by_cust: Dict[str, pd.DataFrame] = {k: g for k, g in prod_merged.groupby("canonical_customer_id")}
    cat_by_cust: Dict[str, pd.DataFrame] = {k: g for k, g in cat_order_counts.groupby("canonical_customer_id")}
    orders_by_cust: Dict[str, pd.DataFrame] = {k: g for k, g in orders_df.groupby("canonical_customer_id")}

    profiles: List[Dict[str, Any]] = []
    tier_counts = {"NO_HISTORY": 0, "LIMITED_HISTORY": 0, "ESTABLISHED_HISTORY": 0}

    for cid in sorted(orders_by_cust.keys()):
        cdf = orders_by_cust[cid]
        total_orders = int(len(cdf))
        total_units = round(float(cdf["total_units"].sum()), 4)
        bsizes = cdf["basket_size"].astype(float)
        avg_bs = round(float(bsizes.mean()), 4)
        med_bs = round(float(bsizes.median()), 4)
        max_bs = int(bsizes.max())
        std_bs = round(float(bsizes.std(ddof=0)), 4) if total_orders > 1 else 0.0

        istats = cust_item_stats.loc[cid]
        distinct_prods = int(istats["distinct_products"])
        distinct_cats = int(istats["distinct_categories"])
        total_lines = int(istats["total_item_lines"])
        unique_prod_ratio = round(distinct_prods / float(total_lines), 6) if total_lines else 0.0

        # Monetary stats if available
        if data.has_monetary:
            total_spend = round(float(cdf["order_total"].sum()), 2)
            aov = round(total_spend / float(total_orders), 2)
        else:
            total_spend = None
            aov = None

        # Temporal recency, observation span, inter-order intervals
        if data.has_calendar_dates and ref_ts is not None:
            ts_sorted = cdf["_ts_utc"].dropna().sort_values()
            last_ts = ts_sorted.iloc[-1]
            first_ts = ts_sorted.iloc[0]
            recency_days = round(max(0.0, (ref_ts - last_ts).total_seconds() / 86400.0), 4)
            obs_span_days = round(max(0.0, (last_ts - first_ts).total_seconds() / 86400.0), 4)
            if len(ts_sorted) >= 2:
                gaps = ts_sorted.diff().dropna().dt.total_seconds() / 86400.0
                avg_gap = round(float(gaps.mean()), 4)
                med_gap = round(float(gaps.median()), 4)
                gap_std = float(gaps.std(ddof=0))
                cv = (gap_std / avg_gap) if avg_gap > 0 else 0.0
                purchase_consistency = round(1.0 / (1.0 + cv), 6)
            else:
                avg_gap = None
                med_gap = None
                purchase_consistency = None
        else:
            recency_days = None
            obs_span_days = None
            dsp = pd.to_numeric(cdf["days_since_prior_order"], errors="coerce").dropna()
            # Preserve relative sequence gaps if genuinely present without claiming calendar span
            avg_gap = round(float(dsp.mean()), 4) if len(dsp) > 0 else None
            med_gap = round(float(dsp.median()), 4) if len(dsp) > 0 else None
            purchase_consistency = None

        # Repeat products & repeat purchase ratio
        p_df = prod_by_cust.get(cid, pd.DataFrame())
        repeat_rows = p_df[p_df["order_cnt"] >= 2] if not p_df.empty else pd.DataFrame()
        repeat_ratio = round(len(repeat_rows) / float(distinct_prods), 6) if distinct_prods else 0.0
        top_products = []
        if not p_df.empty:
            for _, pr in p_df.sort_values(["order_cnt", "qty_sum", "canonical_product_id"], ascending=[False, False, True]).head(5).iterrows():
                cpid = str(pr["canonical_product_id"])
                top_products.append({
                    "canonical_product_id": cpid,
                    "product_name": data.product_lookup.get(cpid, {}).get("product_name", cpid),
                    "order_count": int(pr["order_cnt"]),
                    "total_quantity": float(pr["qty_sum"]),
                })

        # Category concentration & entropy
        c_df = cat_by_cust.get(cid, pd.DataFrame())
        cat_counts = c_df["cat_order_cnt"].astype(int).tolist() if not c_df.empty else []
        cat_entropy = _shannon_normalized_entropy(cat_counts)
        cat_sum = sum(cat_counts)
        cat_hhi = round(sum((c / float(cat_sum)) ** 2 for c in cat_counts), 6) if cat_sum > 0 else 0.0
        pref_cats = []
        if not c_df.empty:
            for _, cr in c_df.sort_values(["cat_order_cnt", "category_slug"], ascending=[False, True]).head(3).iterrows():
                slug = str(cr["category_slug"])
                pref_cats.append({
                    "category_slug": slug,
                    "category_name": data.category_lookup.get(slug, slug),
                    "order_count": int(cr["cat_order_cnt"]),
                    "penetration_ratio": round(int(cr["cat_order_cnt"]) / float(total_orders), 4),
                })

        # Temporal behaviour
        pref_dow = int(cdf["day_of_week"].mode().iloc[0]) if cdf["day_of_week"].notna().any() else None
        pref_hour = int(cdf["hour_of_day"].mode().iloc[0]) if cdf["hour_of_day"].notna().any() else None
        pref_period = str(cdf["shopping_period"].mode().iloc[0]) if cdf["shopping_period"].notna().any() else None
        if data.has_calendar_dates and cdf["is_weekend"].notna().any():
            wknd_share = round(float(cdf["is_weekend"].astype(bool).mean()), 4)
            wkdy_share = round(1.0 - wknd_share, 4)
        else:
            wknd_share = None
            wkdy_share = None

        tier = (
            "ESTABLISHED_HISTORY" if total_orders >= config.established_min_orders
            else "LIMITED_HISTORY" if total_orders >= config.limited_min_orders
            else "NO_HISTORY"
        )
        tier_counts[tier] += 1

        profiles.append({
            "canonical_customer_id": cid,
            "dataset_id": data.dataset_id,
            "is_synthetic": data.is_synthetic,
            "rfm_capability": data.rfm_capability,
            "history_tier": tier,
            "total_orders": total_orders,
            "total_units": total_units,
            "distinct_products": distinct_prods,
            "distinct_categories": distinct_cats,
            "avg_basket_size": avg_bs,
            "median_basket_size": med_bs,
            "max_basket_size": max_bs,
            "basket_size_std": std_bs,
            "total_spend": total_spend,
            "avg_order_value": aov,
            "recency_days": recency_days,
            "observation_period_days": obs_span_days,
            "avg_interpurchase_days": avg_gap,
            "median_interpurchase_days": med_gap,
            "purchase_consistency": purchase_consistency,
            "unique_product_ratio": unique_prod_ratio,
            "repeat_purchase_ratio": repeat_ratio,
            "category_diversity_entropy": cat_entropy,
            "category_concentration_hhi": cat_hhi,
            "preferred_day_of_week": pref_dow,
            "preferred_hour_of_day": pref_hour,
            "preferred_shopping_period": pref_period,
            "weekday_order_share": wkdy_share,
            "weekend_order_share": wknd_share,
            "top_products": top_products,
            "preferred_categories": pref_cats,
        })

    pf = pd.DataFrame(profiles)
    summary = {
        "eligible_customers": int(len(pf)),
        "avg_purchase_frequency": round(float(pf["total_orders"].mean()), 4),
        "median_purchase_frequency": round(float(pf["total_orders"].median()), 4),
        "avg_basket_size": round(float(pf["avg_basket_size"].mean()), 4),
        "avg_repeat_purchase_ratio": round(float(pf["repeat_purchase_ratio"].mean()), 4),
        "avg_order_value": round(float(pf["avg_order_value"].mean()), 2) if data.has_monetary else None,
        "total_revenue": round(float(pf["total_spend"].sum()), 2) if data.has_monetary else None,
    }

    return {
        "dataset_id": data.dataset_id,
        "is_synthetic": data.is_synthetic,
        "rfm_capability": data.rfm_capability,
        "total_customers": len(profiles),
        "history_tiers": tier_counts,
        "summary": summary,
        "profiles": profiles,
    }
