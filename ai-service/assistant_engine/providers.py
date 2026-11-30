"""Provider abstraction wrapping Gemini (LangChain), MockGeminiProvider, and DeterministicOfflineProvider."""

from __future__ import annotations

import json
import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .config import (
    DEFAULT_REQUEST_TIMEOUT_SECONDS,
    get_gemini_api_key,
    get_gemini_model,
    get_max_retries,
    get_provider_mode,
)
from .normalization import resolve_concept
from .recipes import CURATED_RECIPES, find_all_curated_dishes, parse_generic_dish_demands, scale_recipe_specs
from .schemas import AssistantIntent, StructuredLlmPlan
from .security import validate_structured_llm_output

logger = logging.getLogger(__name__)

STRUCTURED_SYSTEM_PROMPT = """You are BasketIQ's grocery intent and recipe parser.
Return ONLY valid JSON matching this schema (no markdown fences, no invented SKUs, no invented prices):
{
  "intent": one of [
    "PRODUCT_SEARCH", "PRODUCT_COMPARISON", "AVAILABILITY_PRICE_CHECK",
    "INGREDIENT_SUBSTITUTION", "MEAL_TO_CART_SINGLE", "MEAL_TO_CART_MULTI",
    "BUDGET_MEAL_PLANNING", "BUDGET_OPTIMIZATION", "PANTRY_EXCLUSION_REFINEMENT",
    "SERVINGS_SCALING", "CART_GAP_COMPLETION", "RECOMMENDATION_EXPLANATION",
    "DIETARY_PREFERENCE_PLANNING", "PROPOSAL_REVISION_CONFIRMATION", "GREETING_CAPABILITIES"
  ],
  "dishes": ["dish name"],
  "servings": integer (1-20),
  "budget": number or null,
  "budgetMode": "strict" or "flexible",
  "dietaryPreferences": ["vegetarian", "gluten_free", "vegan"],
  "excludeItems": ["item already in pantry"],
  "targetProductTerms": ["item1", "item2"],
  "pruneOptional": boolean,
  "ingredients": [
    {"name": "ingredient", "quantityValue": number or null, "quantityUnit": "g"|"kg"|"ml"|"L"|"pcs"|null, "displayQuantity": "200 g", "required": true, "isPantryStaple": false}
  ],
  "assistantSummary": "concise warm helpful sentence (< 45 words)"
}
Guidance:
- Use PRODUCT_COMPARISON with concise product terms in targetProductTerms when comparing products (even if complementary items are also requested).
- Mark liquids (oil, milk, ghee, cream) with volume units (ml or L) and solids with mass units (g or kg).
- If the user asks for a meal or basket AND mentions pantry items they already have in the first message, keep the meal intent (e.g. MEAL_TO_CART_SINGLE) and put those owned items in excludeItems."""


@dataclass
class ProviderResult:
    mode_used: str  # gemini | mock | offline
    model_name: str
    plan: StructuredLlmPlan
    latency_ms: float
    is_fallback: bool = False
    fallback_reason: Optional[str] = None


def _coerce_message_text(content: Any) -> str:
    """Normalize LangChain response.content whether returned as str or structured content-part list."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
            elif hasattr(item, "text"):
                parts.append(str(item.text))
            else:
                parts.append(str(item))
        return "".join(parts)
    return str(content or "")


def _extract_json_block(raw_text: Any) -> Dict[str, Any]:
    text = _coerce_message_text(raw_text).strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, flags=re.IGNORECASE | re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    elif not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end > start:
            text = text[start : end + 1]
    return json.loads(text)


_NUMBER_WORDS: Dict[str, int] = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _extract_servings(msg_lower: str, default_servings: int = 3) -> int:
    m = re.search(
        r"(?:for|serves?|servings?|people|persons?)\s*(?:for\s*)?(\d{1,2})\b"
        r"|\b(\d{1,2})\s*(?:people|persons?|servings?|pax)\b",
        msg_lower,
    )
    if m:
        val = int(m.group(1) or m.group(2))
        if 1 <= val <= 20:
            return val
    word_pat = "|".join(_NUMBER_WORDS.keys())
    wm = re.search(
        rf"(?:for|serves?|servings?)\s+({word_pat})\b|\b({word_pat})\s+(?:people|persons?|servings?|pax)\b",
        msg_lower,
    )
    if wm:
        word = (wm.group(1) or wm.group(2) or "").lower()
        if word in _NUMBER_WORDS:
            return _NUMBER_WORDS[word]
    return default_servings


def _extract_budget(msg_lower: str) -> Optional[float]:
    pat = re.compile(r"(?:under|within|budget|below|max|around|for\s+(?:rs\.?|inr|₹))\s*(?:of\s*)?(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)")
    for m in pat.finditer(msg_lower):
        val = float(m.group(1))
        if 10 <= val <= 100000:
            return val
    cur = re.search(r"(?:₹|rs\.?)\s*(\d+(?:\.\d+)?)", msg_lower)
    if cur:
        val = float(cur.group(1))
        if 10 <= val <= 100000:
            return val
    return None


def _extract_dietary_prefs(msg_lower: str) -> List[str]:
    prefs: List[str] = []
    if any(k in msg_lower for k in ("vegetarian", "veg ", "veg-", "pure veg", "no egg")):
        prefs.append("vegetarian")
    if any(k in msg_lower for k in ("vegan", "dairy-free", "dairy free")):
        prefs.append("vegan")
    if any(k in msg_lower for k in ("gluten free", "gluten-free", "gluten_free")):
        prefs.append("gluten_free")
    return prefs


def _extract_exclusions(msg_lower: str) -> List[str]:
    patterns = [
        r"i\s+(?:already\s+)?have\s+([a-z0-9,\s]+?)(?:\.|$|;|\band budget|\bkeep)",
        r"already\s+own\s+([a-z0-9,\s]+?)(?:\.|$|;)",
        r"exclude\s+([a-z0-9,\s]+?)(?:\.|$|;)",
        r"skip\s+([a-z0-9,\s]+?)(?:\.|$|;)",
        r"without\s+([a-z0-9,\s]+?)(?:\.|$|;)",
    ]
    found: List[str] = []
    for pat in patterns:
        m = re.search(pat, msg_lower)
        if m:
            raw_chunk = m.group(1)
            for part in re.split(r",|\band\b", raw_chunk):
                cleaned = part.strip(" .!?")
                if cleaned and len(cleaned) <= 40:
                    found.append(cleaned)
    return found


def build_deterministic_plan(
    message: str,
    *,
    session_dishes: Optional[List[str]] = None,
    session_servings: int = 3,
    session_budget: Optional[float] = None,
    has_active_proposal: bool = False,
) -> StructuredLlmPlan:
    """Offline rule-based intent & recipe extraction engine (zero external LLM dependency)."""
    msg = (message or "").strip()
    low = msg.lower()

    servings = _extract_servings(low, session_servings)
    budget = _extract_budget(low) or session_budget
    dietary = _extract_dietary_prefs(low)
    exclusions = _extract_exclusions(low)
    dishes = find_all_curated_dishes(low)
    prune_optional = any(k in low for k in ("remove optional", "drop optional", "remove the optional", "only required"))
    budget_mode = "flexible" if "flexible" in low or "around" in low else "strict"

    # Greeting / capabilities
    if re.fullmatch(r"(hi|hello|hey|namaste|help|what can you do\??|capabilities)", low.strip("!.? ")):
        return StructuredLlmPlan(
            intent=AssistantIntent.GREETING_CAPABILITIES,
            servings=servings,
            budget=budget,
            budgetMode=budget_mode,
            dietaryPreferences=dietary,
            assistantSummary="Ask me to plan Indian meals, find in-stock staples, optimize budgets, compare products, or suggest smart basket pairings.",
        )

    # Multi-turn refinement on existing proposal
    if has_active_proposal and exclusions:
        return StructuredLlmPlan(
            intent=AssistantIntent.PANTRY_EXCLUSION_REFINEMENT,
            dishes=session_dishes or [],
            servings=servings,
            budget=budget,
            budgetMode=budget_mode,
            dietaryPreferences=dietary,
            excludeItems=exclusions,
            pruneOptional=prune_optional,
            assistantSummary=f"Updated your basket plan by excluding: {', '.join(exclusions)}.",
        )

    if has_active_proposal and prune_optional:
        return StructuredLlmPlan(
            intent=AssistantIntent.PROPOSAL_REVISION_CONFIRMATION,
            dishes=session_dishes or [],
            servings=servings,
            budget=budget,
            budgetMode=budget_mode,
            dietaryPreferences=dietary,
            pruneOptional=True,
            assistantSummary="Removed optional items so only essential recipe ingredients remain.",
        )

    if has_active_proposal and re.search(r"(make it for|scale to|change servings|for \d+ people|for \d+ persons)", low) and not dishes:
        return StructuredLlmPlan(
            intent=AssistantIntent.SERVINGS_SCALING,
            dishes=session_dishes or [],
            servings=servings,
            budget=budget,
            budgetMode=budget_mode,
            dietaryPreferences=dietary,
            assistantSummary=f"Rescaled ingredient quantities and pack counts for {servings} servings.",
        )

    if has_active_proposal and (budget is not None and any(k in low for k in ("keep it under", "cheaper", "trim", "cut cost", "reduce budget", "budget"))):
        return StructuredLlmPlan(
            intent=AssistantIntent.BUDGET_OPTIMIZATION,
            dishes=session_dishes or [],
            servings=servings,
            budget=budget,
            budgetMode=budget_mode,
            dietaryPreferences=dietary,
            assistantSummary=f"Optimized your basket proposal against your ₹{budget:.0f} budget.",
        )

    # Comparison query
    if "compare" in low or " vs " in low or "versus" in low:
        terms = [t.strip(" ?.,") for t in re.split(r"\bvs\.?\b|\bversus\b|\band\b|,", re.sub(r".*\bcompare\b", "", low)) if t.strip(" ?.,")]
        if not terms:
            terms = [msg]
        return StructuredLlmPlan(
            intent=AssistantIntent.PRODUCT_COMPARISON,
            targetProductTerms=terms[:4],
            servings=servings,
            budget=budget,
            dietaryPreferences=dietary,
            assistantSummary="Here is a side-by-side price and pack comparison from the live BasketIQ catalogue.",
        )

    # Why recommended / MBA explanation
    if any(k in low for k in ("why ", "explain recommendation", "smart addition", "pair with", "what goes with", "complete my basket", "complete my cart", "forget")):
        intent = (
            AssistantIntent.CART_GAP_COMPLETION
            if any(k in low for k in ("complete", "go with", "pair", "add to my cart", "basket"))
            else AssistantIntent.RECOMMENDATION_EXPLANATION
        )
        return StructuredLlmPlan(
            intent=intent,
            targetProductTerms=[msg],
            servings=servings,
            budget=budget,
            dietaryPreferences=dietary,
            assistantSummary="Analyzing complementary items from your active basket using BasketIQ Enhanced MBA.",
        )

    # Substitution query
    if any(k in low for k in ("substitute", "replacement", "instead of", "alternative for", "swap ")):
        cleaned_term = re.sub(r".*(?:substitute for|replacement for|alternative for|instead of|swap)\s*", "", low).strip(" ?.")
        return StructuredLlmPlan(
            intent=AssistantIntent.INGREDIENT_SUBSTITUTION,
            targetProductTerms=[cleaned_term or msg],
            servings=servings,
            budget=budget,
            dietaryPreferences=dietary,
            assistantSummary="Here are category-compatible, dietary-safe alternatives currently in stock.",
        )

    # Meal planning (single / multi / budget / dietary)
    meal_trigger = bool(dishes) or any(
        k in low for k in ("cook", "recipe", "make ", "prepare", "ingredients for", "meal plan", "breakfast", "dinner", "lunch")
    )
    if meal_trigger:
        if not dishes:
            cleaned_dish = msg
            for prefix in ("plan ", "cook ", "make ", "recipe for ", "ingredients for ", "prepare ", "help me make "):
                if prefix in low:
                    cleaned_dish = msg[low.find(prefix) + len(prefix) :].strip(" ?.")
                    break
            cleaned_dish = re.sub(r"\bfor \d+ (?:people|persons|servings)\b", "", cleaned_dish, flags=re.IGNORECASE)
            cleaned_dish = re.sub(r"\bunder ₹?\d+\b", "", cleaned_dish, flags=re.IGNORECASE).strip(" ,.")
            dishes = [cleaned_dish or msg]

        ingredients = []
        for d in dishes:
            if d in CURATED_RECIPES:
                ingredients.extend(scale_recipe_specs(d, servings))
            else:
                ingredients.extend(parse_generic_dish_demands(d, servings))

        if len(dishes) > 1:
            intent = AssistantIntent.MEAL_TO_CART_MULTI
        elif dietary:
            intent = AssistantIntent.DIETARY_PREFERENCE_PLANNING
        elif budget is not None:
            intent = AssistantIntent.BUDGET_MEAL_PLANNING
        else:
            intent = AssistantIntent.MEAL_TO_CART_SINGLE

        return StructuredLlmPlan(
            intent=intent,
            dishes=[d.title() for d in dishes],
            servings=servings,
            budget=budget,
            budgetMode=budget_mode,
            dietaryPreferences=dietary,
            excludeItems=exclusions,
            ingredients=ingredients,
            assistantSummary=f"Grounded ingredient plan prepared for {', '.join(d.title() for d in dishes)} ({servings} servings).",
        )

    # Stock/price check vs general search
    if any(k in low for k in ("price of", "how much", "in stock", "available", "do you have")):
        query_term = re.sub(r".*\b(?:price of|in stock|have|availability of)\b", "", low).strip(" ?.") or msg
        return StructuredLlmPlan(
            intent=AssistantIntent.AVAILABILITY_PRICE_CHECK,
            targetProductTerms=[query_term],
            servings=servings,
            budget=budget,
            dietaryPreferences=dietary,
            assistantSummary="Checked live price and stock availability across the BasketIQ catalogue.",
        )

    return StructuredLlmPlan(
        intent=AssistantIntent.PRODUCT_SEARCH,
        targetProductTerms=[msg],
        servings=servings,
        budget=budget,
        dietaryPreferences=dietary,
        assistantSummary="Matching your request against live in-stock BasketIQ items.",
    )


class ProviderOrchestrator:
    """Coordinates Gemini, MockGemini, and safe DeterministicOffline fallback."""

    def __init__(self, llm_client: Any = None) -> None:
        self._explicit_llm = llm_client

    def _build_gemini_client(self) -> Any:
        if self._explicit_llm is not None:
            return self._explicit_llm
        key = get_gemini_api_key()
        if not key:
            return None
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI

            return ChatGoogleGenerativeAI(
                model=get_gemini_model(),
                google_api_key=key,
                temperature=0.2,
                max_output_tokens=1400,
                timeout=DEFAULT_REQUEST_TIMEOUT_SECONDS,
                max_retries=get_max_retries(),
                response_mime_type="application/json",
            )
        except Exception as exc:
            logger.warning("Gemini adapter initialization skipped safely: %s", type(exc).__name__)
            return None

    def generate_plan(
        self,
        message: str,
        *,
        requested_mode: Optional[str] = None,
        mock_scenario: Optional[str] = None,
        history: Optional[List[Dict[str, str]]] = None,
        session_dishes: Optional[List[str]] = None,
        session_servings: int = 3,
        session_budget: Optional[float] = None,
        has_active_proposal: bool = False,
    ) -> ProviderResult:
        t0 = time.perf_counter()
        mode = (requested_mode or get_provider_mode()).lower()
        configured_model = get_gemini_model()

        # Controlled mock scenario injection (automated tests & offline demo)
        if mode == "mock" or mock_scenario:
            return self._run_mock_provider(
                message=message,
                mock_scenario=mock_scenario,
                session_dishes=session_dishes,
                session_servings=session_servings,
                session_budget=session_budget,
                has_active_proposal=has_active_proposal,
                started=t0,
                configured_model=configured_model,
            )

        if mode == "offline":
            plan = build_deterministic_plan(
                message,
                session_dishes=session_dishes,
                session_servings=session_servings,
                session_budget=session_budget,
                has_active_proposal=has_active_proposal,
            )
            return ProviderResult(
                mode_used="offline",
                model_name="deterministic-offline",
                plan=plan,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                is_fallback=False,
            )

        client = self._build_gemini_client()
        if client is None:
            plan = build_deterministic_plan(
                message,
                session_dishes=session_dishes,
                session_servings=session_servings,
                session_budget=session_budget,
                has_active_proposal=has_active_proposal,
            )
            return ProviderResult(
                mode_used="offline",
                model_name="deterministic-offline",
                plan=plan,
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                is_fallback=(mode == "gemini"),
                fallback_reason="Gemini API key unavailable; running deterministic offline planner." if mode == "gemini" else None,
            )

        # Live or test-injected LangChain client with single retry & strict JSON schema check
        from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

        messages = [SystemMessage(content=STRUCTURED_SYSTEM_PROMPT)]
        for turn in (history or [])[-6:]:
            role = turn.get("role", "user")
            content = str(turn.get("content", ""))[:400]
            messages.append(HumanMessage(content=content) if role == "user" else AIMessage(content=content))
        messages.append(HumanMessage(content=message))

        last_err = None
        attempts = 1 + get_max_retries()
        for _attempt in range(attempts):
            try:
                raw_resp = client.invoke(messages)
                raw_text = raw_resp.content if hasattr(raw_resp, "content") else raw_resp
                raw_json = _extract_json_block(raw_text)
                validated = validate_structured_llm_output(raw_json)
                return ProviderResult(
                    mode_used="gemini",
                    model_name=configured_model,
                    plan=validated,
                    latency_ms=round((time.perf_counter() - t0) * 1000, 2),
                    is_fallback=False,
                )
            except Exception as exc:
                last_err = type(exc).__name__

        # Safe fallback to deterministic offline planning
        plan = build_deterministic_plan(
            message,
            session_dishes=session_dishes,
            session_servings=session_servings,
            session_budget=session_budget,
            has_active_proposal=has_active_proposal,
        )
        return ProviderResult(
            mode_used="offline",
            model_name="deterministic-offline",
            plan=plan,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            is_fallback=True,
            fallback_reason=f"Provider fallback after {last_err or 'unavailable'}",
        )

    def _run_mock_provider(
        self,
        *,
        message: str,
        mock_scenario: Optional[str],
        session_dishes: Optional[List[str]],
        session_servings: int,
        session_budget: Optional[float],
        has_active_proposal: bool,
        started: float,
        configured_model: str,
    ) -> ProviderResult:
        scenario = (mock_scenario or "success").lower()
        if scenario in {"timeout", "quota_429", "network_error"}:
            plan = build_deterministic_plan(
                message,
                session_dishes=session_dishes,
                session_servings=session_servings,
                session_budget=session_budget,
                has_active_proposal=has_active_proposal,
            )
            return ProviderResult(
                mode_used="offline",
                model_name="deterministic-offline",
                plan=plan,
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
                is_fallback=True,
                fallback_reason=f"Simulated provider {scenario}; switched cleanly to offline grounded planner.",
            )

        if scenario == "malformed_json":
            try:
                _extract_json_block("{not valid json")
            except Exception:
                plan = build_deterministic_plan(
                    message,
                    session_dishes=session_dishes,
                    session_servings=session_servings,
                    session_budget=session_budget,
                    has_active_proposal=has_active_proposal,
                )
                return ProviderResult(
                    mode_used="offline",
                    model_name="deterministic-offline",
                    plan=plan,
                    latency_ms=round((time.perf_counter() - started) * 1000, 2),
                    is_fallback=True,
                    fallback_reason="Provider emitted invalid schema; reverted safely to deterministic offline planner.",
                )

        if scenario == "hallucinated_price_and_sku":
            plan = build_deterministic_plan(
                message,
                session_dishes=session_dishes,
                session_servings=session_servings,
                session_budget=session_budget,
                has_active_proposal=has_active_proposal,
            )
            # Validate rejects/strips any invented price keys if fed as raw JSON
            raw_mock = plan.model_dump(mode="json")
            raw_mock["price"] = 9999.0
            raw_mock["costPrice"] = 123.0
            validated = validate_structured_llm_output(raw_mock)
            return ProviderResult(
                mode_used="mock",
                model_name=f"{configured_model}-mock",
                plan=validated,
                latency_ms=round((time.perf_counter() - started) * 1000, 2),
            )

        plan = build_deterministic_plan(
            message,
            session_dishes=session_dishes,
            session_servings=session_servings,
            session_budget=session_budget,
            has_active_proposal=has_active_proposal,
        )
        return ProviderResult(
            mode_used="mock",
            model_name=f"{configured_model}-mock",
            plan=plan,
            latency_ms=round((time.perf_counter() - started) * 1000, 2),
        )
