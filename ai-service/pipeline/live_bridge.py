"""
Protected internal analytics bridge client connecting Python pipeline to Spring Boot MySQL orders.
Enforces X-Internal-Secret authentication, zero-PII export validation, and duplicate prevention.
"""

import logging
import os
from typing import Dict, Any, List, Optional
import httpx
import pandas as pd

logger = logging.getLogger(__name__)

PII_FORBIDDEN_FIELDS = {"email", "phone", "shippingAddress", "password", "passwordHash", "gatewaySignature", "gatewayPaymentId"}


def fetch_live_orders_and_catalogue(
    backend_internal_url: Optional[str] = None,
    internal_secret: Optional[str] = None,
    page_size: int = 200,
) -> Dict[str, Any]:
    """
    Fetch paginated pseudonymous live orders and catalogue records from Spring Boot
    /api/internal/analytics/* endpoints. Handles offline backend safely.
    """
    base_url = (backend_internal_url or os.getenv("BACKEND_INTERNAL_URL", "http://127.0.0.1:8081/api/internal")).rstrip("/")
    secret = (internal_secret or os.getenv("AI_INTERNAL_KEY", "")).strip()
    if not secret:
        return {"status": "UNCONFIGURED_SECRET", "orders": [], "catalogue": []}

    headers = {"X-Internal-Secret": secret}
    all_orders: List[Dict[str, Any]] = []
    seen_tx_ids = set()
    catalogue: List[Dict[str, Any]] = []

    try:
        with httpx.Client(timeout=httpx.Timeout(5.0, connect=1.0)) as client:
            cat_resp = client.get(f"{base_url}/analytics/catalogue", headers=headers)
            if cat_resp.status_code != 200:
                return {"status": f"HTTP_{cat_resp.status_code}", "orders": [], "catalogue": []}
            catalogue = cat_resp.json().get("data", [])

            page = 0
            while True:
                ord_resp = client.get(
                    f"{base_url}/analytics/orders",
                    params={"page": page, "size": page_size},
                    headers=headers,
                )
                if ord_resp.status_code != 200:
                    return {"status": f"HTTP_{ord_resp.status_code}", "orders": all_orders, "catalogue": catalogue}
                data = ord_resp.json().get("data", {})
                batch = data.get("orders", [])
                for row in batch:
                    # Assert zero PII leakage from bridge
                    leaked = PII_FORBIDDEN_FIELDS.intersection(row.keys())
                    if leaked:
                        raise ValueError(f"PII field(s) unexpectedly present in analytics bridge payload: {sorted(leaked)}")
                    oid = str(row.get("orderId"))
                    if oid not in seen_tx_ids:
                        seen_tx_ids.add(oid)
                        all_orders.append(row)
                if data.get("last", True) or not batch:
                    break
                page += 1
    except httpx.RequestError as exc:
        logger.warning("Live order analytics bridge unreachable: %s", type(exc).__name__)
        return {"status": "SERVICE_UNAVAILABLE", "orders": [], "catalogue": []}

    return {"status": "OK", "orders": all_orders, "catalogue": catalogue}


def normalize_live_orders_to_dataframes(orders: List[Dict[str, Any]], catalogue: List[Dict[str, Any]]):
    """Convert live bridge JSON payloads into DataFrames compatible with preprocess_canonical_csv_dataset."""
    order_rows = []
    item_rows = []
    for o in orders:
        oid = str(o["orderId"])
        order_rows.append({
            "order_id": oid,
            "customer_id": o.get("pseudonymousCustomerId", "app_user:unknown"),
            "order_sequence": None,
            "transaction_timestamp": o.get("createdAt"),
            "day_of_week": None,
            "hour_of_day": None,
            "days_since_prior_order": None,
            "transaction_status": o.get("orderStatus", "PENDING_PAYMENT"),
            "is_synthetic": False,
        })
        for it in o.get("items", []):
            pid = it.get("sku") or str(it.get("productId"))
            item_rows.append({
                "order_id": oid,
                "product_id": pid,
                "quantity": it.get("quantity", 1),
                "unit_price": it.get("unitPrice"),
                "currency": o.get("currency", "INR"),
            })

    prod_rows = [
        {
            "product_id": p.get("sku") or str(p.get("id")),
            "sku": p.get("sku"),
            "product_name": p.get("name"),
        }
        for p in catalogue
    ]
    return pd.DataFrame(order_rows), pd.DataFrame(item_rows), pd.DataFrame(prod_rows)
