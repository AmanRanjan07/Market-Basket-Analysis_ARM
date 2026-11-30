"""
Customer Product Affinity, Category Affinity & Segment-Level Preferences (Phase 5).
Vectorized over training orders; enforces minimum evidence thresholds and fallback rules.
"""

import math
from typing import Any, Dict, List
import pandas as pd

from .config import IntelligenceConfig
from .loader import LoadedIntelligenceData


def compute_customer_and_segment_affinities(
    data: LoadedIntelligenceData,
    profiles_payload: Dict[str, Any],
    rfm_payload: Dict[str, Any],
    clustering_payload: Dict[str, Any],
    config: IntelligenceConfig,
) -> Dict[str, Any]:
    """
    Compute:
      1. Customer-product affinity: order frequency = orders_with_p / total_orders, quantity, recency decay.
      2. Customer-category affinity: distinct-order penetration (anti-inflation), spend share, quantity share.
      3. Segment-level & Cluster-level product/category preferences with global fallback on small segments.
    """
    items_df = data.items_df
    orders_df = data.orders_df

    if items_df.empty or orders_df.empty:
        return {
            "customer_product_affinity": {},
            "customer_category_affinity": {},
            "segment_product_affinity": {},
            "global_product_popularity": [],
        }

    cust_orders_count = orders_df.groupby("canonical_customer_id")["canonical_transaction_id"].nunique().to_dict()
    total_train_orders = data.total_training_transactions

    ref_ts = (
        pd.to_datetime(data.training_cutoff_timestamp, utc=True)
        if data.has_calendar_dates and data.training_cutoff_timestamp
        else None
    )
    half_life = float(config.recency_half_life_days)
    decay_lambda = math.log(2.0) / half_life

    # 1. Customer-Product Affinity
    prod_agg = (
        items_df.groupby(["canonical_customer_id", "canonical_product_id"])
        .agg(
            order_count=("canonical_transaction_id", "nunique"),
            total_quantity=("quantity", "sum"),
            last_ts=("_ts_utc", "max"),
        )
        .reset_index()
    )

    cust_prod_affinity: Dict[str, List[Dict[str, Any]]] = {}
    for _, r in prod_agg.iterrows():
        cid = str(r["canonical_customer_id"])
        cpid = str(r["canonical_product_id"])
        c_total = int(cust_orders_count.get(cid, 0))
        if c_total <= 0:
            continue
        oc = int(r["order_count"])
        freq = oc / float(c_total)
        if data.has_calendar_dates and ref_ts is not None and pd.notna(r["last_ts"]):
            age_days = max(0.0, (ref_ts - r["last_ts"]).total_seconds() / 86400.0)
            rec_decay = math.exp(-decay_lambda * age_days)
        else:
            age_days = None
            rec_decay = 1.0  # Explicitly neutral when dataset has no calendar timestamps

        cust_prod_affinity.setdefault(cid, []).append({
            "canonical_product_id": cpid,
            "order_count": oc,
            "customer_order_frequency": round(freq, 6),
            "total_quantity": round(float(r["total_quantity"]), 4),
            "repeat_purchased": oc >= 2,
            "days_since_last_purchase": round(age_days, 4) if age_days is not None else None,
            "recency_decay_weight": round(rec_decay, 6),
            "decayed_frequency": round(freq * rec_decay, 6),
        })

    for cid in cust_prod_affinity:
        cust_prod_affinity[cid].sort(key=lambda x: (-x["decayed_frequency"], -x["order_count"], x["canonical_product_id"]))

    # 2. Customer-Category Affinity (count each category at most once per order)
    cat_agg = (
        items_df.groupby(["canonical_customer_id", "category_slug"])
        .agg(
            cat_orders=("canonical_transaction_id", "nunique"),
            cat_quantity=("quantity", "sum"),
            last_ts=("_ts_utc", "max"),
        )
        .reset_index()
    )
    if data.has_monetary:
        cat_spend = (
            items_df.groupby(["canonical_customer_id", "category_slug"])["line_total"]
            .sum()
            .reset_index(name="cat_spend")
        )
        cust_spend_map = orders_df.groupby("canonical_customer_id")["order_total"].sum().to_dict()
        cat_agg = cat_agg.merge(cat_spend, on=["canonical_customer_id", "category_slug"], how="left")
    else:
        cust_spend_map = {}
        cat_agg["cat_spend"] = None

    cust_qty_map = orders_df.groupby("canonical_customer_id")["total_units"].sum().to_dict()

    cust_cat_affinity: Dict[str, List[Dict[str, Any]]] = {}
    for _, r in cat_agg.iterrows():
        cid = str(r["canonical_customer_id"])
        slug = str(r["category_slug"])
        c_orders = int(cust_orders_count.get(cid, 0))
        if c_orders <= 0:
            continue
        c_hits = int(r["cat_orders"])
        pen = c_hits / float(c_orders)
        tot_qty = float(cust_qty_map.get(cid, 0.0))
        qty_share = float(r["cat_quantity"]) / tot_qty if tot_qty > 0 else 0.0
        if data.has_monetary and float(cust_spend_map.get(cid, 0.0)) > 0:
            spend_share = round(float(r["cat_spend"]) / float(cust_spend_map[cid]), 6)
        else:
            spend_share = None

        if data.has_calendar_dates and ref_ts is not None and pd.notna(r["last_ts"]):
            age_days = round(max(0.0, (ref_ts - r["last_ts"]).total_seconds() / 86400.0), 4)
        else:
            age_days = None

        cust_cat_affinity.setdefault(cid, []).append({
            "category_slug": slug,
            "category_name": data.category_lookup.get(slug, slug),
            "order_count": c_hits,
            "basket_penetration": round(pen, 6),
            "quantity_share": round(qty_share, 6),
            "spend_share": spend_share,
            "days_since_last_purchase": age_days,
        })

    for cid in cust_cat_affinity:
        cust_cat_affinity[cid].sort(key=lambda x: (-x["basket_penetration"], -x["order_count"], x["category_slug"]))

    # Global training product popularity (used cleanly for cold-start / small-segment fallbacks)
    global_prod_hits = (
        items_df.groupby("canonical_product_id")["canonical_transaction_id"]
        .nunique()
        .reset_index(name="order_count")
        .sort_values(["order_count", "canonical_product_id"], ascending=[False, True])
    )
    global_popularity = [
        {
            "canonical_product_id": str(r["canonical_product_id"]),
            "product_name": data.product_lookup.get(str(r["canonical_product_id"]), {}).get("product_name", str(r["canonical_product_id"])),
            "order_count": int(r["order_count"]),
            "basket_penetration": round(int(r["order_count"]) / float(total_train_orders), 6),
        }
        for _, r in global_prod_hits.iterrows()
    ]

    # 3. Segment-Level & Cluster-Level Product & Category Preferences
    rfm_map = {r["canonical_customer_id"]: r["rfm_segment"] for r in rfm_payload.get("rfm_records", [])}
    cluster_map = {
        a["canonical_customer_id"]: f"cluster_{a['cluster_id']}:{a['cluster_label']}"
        for a in clustering_payload.get("assignments", [])
    }

    def _build_group_stats(group_map: Dict[str, str], group_type: str) -> Dict[str, Any]:
        o_df = orders_df.copy()
        o_df["_grp"] = o_df["canonical_customer_id"].map(group_map)
        i_df = items_df.copy()
        i_df["_grp"] = i_df["canonical_customer_id"].map(group_map)

        out: Dict[str, Any] = {}
        for grp_name, g_orders in o_df.dropna(subset=["_grp"]).groupby("_grp"):
            n_cust = int(g_orders["canonical_customer_id"].nunique())
            n_orders = int(len(g_orders))
            g_items = i_df[i_df["_grp"] == grp_name]

            if n_cust < config.min_segment_customers:
                out[str(grp_name)] = {
                    "group_type": group_type,
                    "group_name": str(grp_name),
                    "customer_count": n_cust,
                    "order_count": n_orders,
                    "evidence_sufficient": False,
                    "fallback_used": "GLOBAL_TRAINING_POPULARITY",
                    "top_products": global_popularity[:15],
                    "category_preferences": [],
                }
                continue

            p_hits = (
                g_items.groupby("canonical_product_id")["canonical_transaction_id"]
                .nunique()
                .reset_index(name="order_count")
                .sort_values(["order_count", "canonical_product_id"], ascending=[False, True])
            )
            c_hits = (
                g_items.groupby("category_slug")["canonical_transaction_id"]
                .nunique()
                .reset_index(name="order_count")
                .sort_values(["order_count", "category_slug"], ascending=[False, True])
            )
            period_vc = g_orders["shopping_period"].dropna().value_counts(normalize=True)

            out[str(grp_name)] = {
                "group_type": group_type,
                "group_name": str(grp_name),
                "customer_count": n_cust,
                "order_count": n_orders,
                "avg_basket_size": round(float(g_orders["basket_size"].mean()), 4),
                "evidence_sufficient": True,
                "fallback_used": None,
                "preferred_shopping_periods": {str(k): round(float(v), 4) for k, v in period_vc.items()},
                "product_penetration": {
                    str(r["canonical_product_id"]): round(int(r["order_count"]) / float(n_orders), 6)
                    for _, r in p_hits.iterrows()
                },
                "top_products": [
                    {
                        "canonical_product_id": str(r["canonical_product_id"]),
                        "product_name": data.product_lookup.get(str(r["canonical_product_id"]), {}).get("product_name", str(r["canonical_product_id"])),
                        "order_count": int(r["order_count"]),
                        "basket_penetration": round(int(r["order_count"]) / float(n_orders), 6),
                    }
                    for _, r in p_hits.head(20).iterrows()
                ],
                "category_preferences": [
                    {
                        "category_slug": str(r["category_slug"]),
                        "category_name": data.category_lookup.get(str(r["category_slug"]), str(r["category_slug"])),
                        "order_count": int(r["order_count"]),
                        "basket_penetration": round(int(r["order_count"]) / float(n_orders), 6),
                    }
                    for _, r in c_hits.iterrows()
                ],
            }
        return out

    segment_stats = {
        "rfm_segments": _build_group_stats(rfm_map, "rfm_segment"),
        "kmeans_clusters": _build_group_stats(cluster_map, "kmeans_cluster"),
    }

    return {
        "customer_product_affinity": cust_prod_affinity,
        "customer_category_affinity": cust_cat_affinity,
        "segment_product_affinity": segment_stats,
        "global_product_popularity": global_popularity,
    }
