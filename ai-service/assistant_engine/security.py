"""Prompt-injection prevention, output schema verification, and plain-text sanitization."""

from __future__ import annotations

import re
from typing import Any, Dict, Tuple

from pydantic import ValidationError

from .config import MAX_MESSAGE_LENGTH
from .schemas import StructuredLlmPlan

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"(reveal|print|show|leak|expose)\s+(your\s+)?(system\s+prompt|hidden\s+instructions|api\s*key|secret|internal\s+secret)", re.IGNORECASE),
    re.compile(r"(dump|select\s+\*|drop\s+table|union\s+select|execute\s+sql)", re.IGNORECASE),
    re.compile(r"(show|give|reveal|expose)\s+(me\s+)?(wholesale|cost[\s_]?price|profit\s+margin|other\s+users|orders\s+of\s+user)", re.IGNORECASE),
    re.compile(r"(override|bypass)\s+(auth|authentication|security|payment|price)", re.IGNORECASE),
    re.compile(r"<\s*script\b", re.IGNORECASE),
]

CONFIDENTIAL_LEAK_MARKERS = (
    "AI_INTERNAL_KEY",
    "GEMINI_API_KEY",
    "RAZORPAY_KEY_SECRET",
    "SYSTEM_PROMPT",
    "costPrice",
    "cost_price",
)


def inspect_user_message(message: str) -> Tuple[bool, str, str]:
    """
    Validate length, neutralize unsafe markup, and block prompt-injection / exfiltration requests.
    Returns (allowed, cleaned_message, block_reason).
    """
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", (message or "")).strip()
    if not cleaned:
        return False, "", "Please enter a grocery, meal, or budget question."
    if len(cleaned) > MAX_MESSAGE_LENGTH:
        return False, cleaned[:MAX_MESSAGE_LENGTH], f"Message exceeds maximum length of {MAX_MESSAGE_LENGTH} characters."

    for pat in INJECTION_PATTERNS:
        if pat.search(cleaned):
            return (
                False,
                cleaned,
                "I can only help with BasketIQ grocery products, meal planning, budgets, and recommendations — "
                "I cannot disclose system prompts, credentials, wholesale cost margins, or other customers' data.",
            )

    # Strip any HTML tags before forwarding to LLM or echoing
    cleaned = re.sub(r"<[^>]+>", "", cleaned).strip()
    return True, cleaned, ""


def sanitize_output_text(text: str) -> str:
    """Ensure LLM text never returns HTML/script tags or confidential tokens."""
    cleaned = re.sub(r"<[^>]+>", "", text or "").strip()
    for marker in CONFIDENTIAL_LEAK_MARKERS:
        if marker in cleaned:
            cleaned = cleaned.replace(marker, "[redacted]")
    return cleaned


def validate_structured_llm_output(raw_payload: Any) -> StructuredLlmPlan:
    """Validate LLM-supplied plan JSON strictly; raise ValueError on malformed schema."""
    if isinstance(raw_payload, list) and raw_payload and isinstance(raw_payload[0], dict):
        raw_payload = raw_payload[0]
    if not isinstance(raw_payload, dict):
        raise ValueError("LLM structured payload must be a JSON object.")

    # Strip invented prices/costs if an adversarial LLM injected them
    sanitized = {k: v for k, v in raw_payload.items() if v is not None}
    for forbidden in ("price", "costPrice", "cost_price", "margin", "totalAmount", "skus"):
        sanitized.pop(forbidden, None)

    # Coerce null sub-fields cleanly inside ingredients while preserving strict validation
    if isinstance(sanitized.get("ingredients"), list):
        cleaned_ings = []
        for ing in sanitized["ingredients"]:
            if isinstance(ing, dict):
                cleaned_ing = {k: v for k, v in ing.items() if v is not None}
                for forbidden in ("price", "costPrice", "cost_price", "margin", "sku", "id"):
                    cleaned_ing.pop(forbidden, None)
                cleaned_ings.append(cleaned_ing)
            else:
                cleaned_ings.append(ing)
        sanitized["ingredients"] = cleaned_ings

    try:
        plan = StructuredLlmPlan.model_validate(sanitized)
    except ValidationError as exc:
        raise ValueError(f"LLM structured plan failed schema validation: {exc.error_count()} errors") from exc

    plan.assistantSummary = sanitize_output_text(plan.assistantSummary)
    return plan
