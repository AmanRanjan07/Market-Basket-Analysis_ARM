"""Compatibility facade over the modular Phase 8 BasketIQ assistant_engine package."""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

import httpx
from dotenv import load_dotenv

from assistant_engine.config import INSECURE_PLACEHOLDER_SECRETS, get_backend_internal_url, get_gemini_api_key, get_gemini_model
from assistant_engine.schemas import AssistantMessageRequest
from assistant_engine.service import BasketIQAssistantService

load_dotenv()

logger = logging.getLogger(__name__)

BACKEND_URL = get_backend_internal_url()
GEMINI_KEY = get_gemini_api_key()
GEMINI_MODEL = get_gemini_model()

SYSTEM_PROMPT = (
    "You are a helpful, catalogue-grounded Shopping Assistant for BasketIQ intelligent Indian supermarket. "
    "Never invent product prices, SKUs, stock availability, wholesale cost margins, or user data."
)


def get_internal_key() -> str:
    key = os.getenv("AI_INTERNAL_KEY", "").strip()
    return "" if key in INSECURE_PLACEHOLDER_SECRETS else key


def search_store_catalog(query: str, limit: int = 4) -> List[Dict[str, Any]]:
    """Search sanitized products from the Spring Boot internal store catalog."""
    internal_key = get_internal_key()
    if not query or not query.strip() or not internal_key:
        return []
    url = f"{get_backend_internal_url()}/products/search"
    headers = {"X-Internal-Secret": internal_key}
    try:
        with httpx.Client(timeout=httpx.Timeout(1.0, connect=0.3)) as client:
            resp = client.get(url, params={"q": query.strip(), "limit": limit}, headers=headers)
            if resp.status_code == 200:
                data = resp.json()
                return data.get("data", [])
    except Exception as exc:
        logger.debug("Catalog search unavailable for query=%s: %s", query.strip(), type(exc).__name__)
    return []


class GroceryAssistant:
    """Backward-compatible wrapper around BasketIQAssistantService (supports legacy test hooks)."""

    def __init__(self) -> None:
        self.llm: Any = None
        self._init_llm()
        self._service: Optional[BasketIQAssistantService] = None

    def _init_llm(self) -> None:
        key = get_gemini_api_key()
        if key:
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI

                self.llm = ChatGoogleGenerativeAI(
                    model=get_gemini_model(),
                    google_api_key=key,
                    temperature=0.2,
                    max_output_tokens=700,
                    timeout=10.0,
                    max_retries=0,
                )
            except Exception as exc:
                logger.warning("Could not initialize LangChain ChatGoogleGenerativeAI: %s", type(exc).__name__)
                self.llm = None

    def _get_service(self) -> BasketIQAssistantService:
        # Respect test overrides via `GroceryAssistant.__new__(GroceryAssistant)` + `obj.llm = mock`
        llm_ref = self.__dict__.get("llm", None)
        svc = self.__dict__.get("_service", None)
        if svc is None or getattr(svc.providers, "_explicit_llm", None) is not llm_ref:
            svc = BasketIQAssistantService(
                legacy_search_hook=lambda q, lim: search_store_catalog(q, lim),
                llm_client=llm_ref,
            )
            self._service = svc
        return svc

    def plan_meal_ingredients(
        self,
        dish_name: str,
        servings: int = 3,
        budget: Optional[float] = None,
        budget_mode: str = "strict",
        dietary_preferences: Optional[List[str]] = None,
        exclude_items: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        summary = self._get_service().plan_meal_ingredients(
            dish_name=dish_name,
            servings=servings,
            budget=budget,
            budget_mode=budget_mode,
            dietary_preferences=dietary_preferences,
            exclude_items=exclude_items,
        )
        return summary.model_dump(mode="json")

    def chat(
        self,
        message: str,
        history: Optional[List[Dict[str, str]]] = None,
        user_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        scope = f"app_user:{user_id}" if user_id is not None else "guest:legacy"
        resp = self._get_service().handle_message(
            AssistantMessageRequest(
                message=message,
                history=history,
                customerScope=scope,
                customerId=f"app_user:{user_id}" if user_id is not None else None,
            )
        )
        payload = resp.model_dump(mode="json")
        # Legacy chat keys preserved cleanly for existing consumers/tests
        payload["suggestedProducts"] = payload.get("products", [])[:4]
        return payload


assistant = GroceryAssistant()
