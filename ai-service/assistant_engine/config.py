"""Configuration and security defaults for the BasketIQ Phase 8 Assistant Engine."""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

AI_SERVICE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = AI_SERVICE_DIR.parent
DEFAULT_CATALOGUE_JSON = PROJECT_ROOT / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"
DEFAULT_EVAL_FIXTURES = PROJECT_ROOT / "data" / "eval" / "phase8_assistant_fixtures.json"

INSECURE_PLACEHOLDER_SECRETS = {
    "",
    "smart_grocery_internal_secret_token_987654321",
    "change_me_internal_secret",
    "change_me_strong_internal_service_shared_secret",
    "your_internal_secret_here",
}

GEMINI_PLACEHOLDER_KEYS = {
    "",
    "your_gemini_api_key_here",
    "change_me",
}

FREE_DELIVERY_THRESHOLD = Decimal("500.00")
STANDARD_DELIVERY_FEE = Decimal("40.00")

MAX_MESSAGE_LENGTH = 1200
MAX_HISTORY_TURNS = 8
MAX_ACTIVE_SESSIONS = 500
SESSION_TTL_SECONDS = 1800
CATALOG_CACHE_TTL_SECONDS = 30.0
DEFAULT_REQUEST_TIMEOUT_SECONDS = 10.0


def get_internal_key() -> str:
    key = os.getenv("AI_INTERNAL_KEY", "").strip()
    return "" if key in INSECURE_PLACEHOLDER_SECRETS else key


def get_backend_internal_url() -> str:
    return os.getenv("BACKEND_INTERNAL_URL", "http://localhost:8081/api/internal").rstrip("/")


def get_gemini_api_key() -> str:
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return "" if key in GEMINI_PLACEHOLDER_KEYS else key


def get_gemini_model() -> str:
    return os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip() or "gemini-2.5-flash-lite"


def get_provider_mode() -> str:
    """Return configured provider mode: auto | gemini | mock | offline."""
    mode = os.getenv("ASSISTANT_PROVIDER_MODE", "auto").strip().lower()
    return mode if mode in {"auto", "gemini", "mock", "offline"} else "auto"


def get_max_retries() -> int:
    """Return explicit LLM retry cap (0 disables silent SDK retries to bound API spend)."""
    try:
        val = int(os.getenv("ASSISTANT_MAX_RETRIES", "0").strip())
        return max(0, min(val, 2))
    except ValueError:
        return 0
