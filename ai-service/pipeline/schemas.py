"""
Canonical transaction data model, validation constants, and temporal policy
for BasketIQ Phase 3 data engineering.
"""

from typing import Dict, Any

TIMEZONE_POLICY = "Asia/Kolkata"
SUPPORTED_CURRENCIES = {"INR", "USD", "UNAVAILABLE"}

ALLOWED_STATUSES = {
    "COMPLETED",
    "CONFIRMED",
    "PROCESSING",
    "SHIPPED",
    "DELIVERED",
    "CANCELLED",
    "PAYMENT_FAILED",
    "PENDING_PAYMENT",
    "RETURNED",
    "REFUNDED",
    "UNKNOWN_UNAVAILABLE",
}

COMPLETED_STATUSES = {"COMPLETED", "CONFIRMED", "PROCESSING", "SHIPPED", "DELIVERED"}
EXCLUDED_STATUSES = {"CANCELLED", "PAYMENT_FAILED", "PENDING_PAYMENT", "RETURNED", "REFUNDED"}

CANONICAL_COLUMNS = [
    "source_dataset",
    "source_transaction_id",
    "source_customer_id",
    "source_product_id",
    "canonical_transaction_id",
    "canonical_customer_id",
    "canonical_product_id",
    "quantity",
    "unit_price",
    "currency",
    "cost_price",
    "transaction_timestamp",
    "order_sequence",
    "day_of_week",
    "hour_of_day",
    "days_since_prior_order",
    "transaction_status",
    "is_synthetic",
    "source_record_reference",
]

CANONICAL_JSON_SCHEMA: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "BasketIQCanonicalTransactionItem",
    "type": "object",
    "required": [
        "source_dataset",
        "source_transaction_id",
        "source_product_id",
        "canonical_transaction_id",
        "canonical_customer_id",
        "canonical_product_id",
        "quantity",
        "transaction_status",
        "is_synthetic",
    ],
    "properties": {
        "source_dataset": {"type": "string"},
        "source_transaction_id": {"type": "string"},
        "source_customer_id": {"type": ["string", "null"]},
        "source_product_id": {"type": "string"},
        "canonical_transaction_id": {"type": "string"},
        "canonical_customer_id": {"type": "string"},
        "canonical_product_id": {"type": "string"},
        "quantity": {"type": "number", "exclusiveMinimum": 0},
        "unit_price": {"type": ["number", "null"], "minimum": 0},
        "currency": {"type": ["string", "null"]},
        "cost_price": {"type": ["number", "null"], "minimum": 0},
        "transaction_timestamp": {"type": ["string", "null"], "format": "date-time"},
        "order_sequence": {"type": ["integer", "null"], "minimum": 1},
        "day_of_week": {"type": ["integer", "null"], "minimum": 0, "maximum": 6},
        "hour_of_day": {"type": ["integer", "null"], "minimum": 0, "maximum": 23},
        "days_since_prior_order": {"type": ["number", "null"], "minimum": 0},
        "transaction_status": {"type": "string", "enum": sorted(ALLOWED_STATUSES)},
        "is_synthetic": {"type": "boolean"},
        "source_record_reference": {"type": ["string", "null"]},
    },
}
