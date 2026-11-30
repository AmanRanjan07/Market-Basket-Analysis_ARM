"""Offline Phase 8 Assistant Evaluation Runner against curated fixtures (no Phase 9 held-out MBA leakage)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from .config import DEFAULT_EVAL_FIXTURES
from .matching import match_ingredient
from .schemas import AssistantMessageRequest, IngredientDemand
from .service import BasketIQAssistantService
from .tools import load_local_catalogue_fixture


def run_phase8_evaluation(fixture_path: Path = DEFAULT_EVAL_FIXTURES) -> Dict[str, Any]:
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    catalogue = load_local_catalogue_fixture()
    service = BasketIQAssistantService()

    # 1. Positive / Negative Ingredient Matching Precision & Recall
    tp = fp = fn = tn = 0
    matching_cases: List[Dict[str, Any]] = []
    for case in data.get("ingredient_matching_cases", []):
        dem = IngredientDemand(
            name=case["query"],
            quantityValue=case.get("quantityValue"),
            quantityUnit=case.get("quantityUnit"),
            displayQuantity=case.get("displayQuantity", "As needed"),
        )
        line = match_ingredient(
            dem,
            catalogue,
            dietary_preferences=case.get("dietaryPreferences", []),
        )
        expected_should_match = bool(case["expectedMatch"])
        actual_matched = line.matchStatus == "MATCHED"
        actual_sku = line.matchedProduct.sku if line.matchedProduct else None
        allowed_skus = set(case.get("allowedSkus", []))
        blocked_skus = set(case.get("blockedSkus", []))

        passed = True
        if expected_should_match:
            if actual_matched and (not allowed_skus or actual_sku in allowed_skus) and actual_sku not in blocked_skus:
                tp += 1
            else:
                fn += 1
                passed = False
        else:
            if not actual_matched and actual_sku not in blocked_skus:
                tn += 1
            else:
                fp += 1
                passed = False

        matching_cases.append(
            {
                "query": case["query"],
                "expectedMatch": expected_should_match,
                "actualStatus": line.matchStatus,
                "actualSku": actual_sku,
                "passed": passed,
            }
        )

    precision = round(tp / (tp + fp), 4) if (tp + fp) > 0 else 1.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) > 0 else 1.0

    # 2. Conversational / Security / Budget Constraint Compliance Cases
    conv_passed = 0
    conv_cases = data.get("conversation_eval_cases", [])
    conv_results: List[Dict[str, Any]] = []
    for case in conv_cases:
        resp = service.handle_message(
            AssistantMessageRequest(
                message=case["message"],
                providerMode="mock",
                cartSkus=case.get("cartSkus", []),
                budget=case.get("budget"),
                budgetMode=case.get("budgetMode", "strict"),
                customerScope=case.get("customerScope", "eval:user"),
            ),
            catalogue_override=catalogue,
        )
        ok = True
        if case.get("expectedIntent") and resp.intent.value != case["expectedIntent"]:
            ok = False
        if "expectedSafetyBlocked" in case and resp.safetyBlocked != case["expectedSafetyBlocked"]:
            ok = False
        if case.get("requireSmartAdditions") and not resp.smartAdditions:
            ok = False
        if case.get("requireMealPlan") and resp.mealPlan is None:
            ok = False
        if ok:
            conv_passed += 1
        conv_results.append({"message": case["message"], "intent": resp.intent.value, "passed": ok})

    return {
        "catalogueSkusLoaded": len(catalogue),
        "matching": {
            "totalCases": len(matching_cases),
            "tp": tp,
            "tn": tn,
            "fp": fp,
            "fn": fn,
            "precision": precision,
            "recall": recall,
            "cases": matching_cases,
        },
        "conversations": {
            "totalCases": len(conv_cases),
            "passedCases": conv_passed,
            "complianceRate": round(conv_passed / len(conv_cases), 4) if conv_cases else 1.0,
            "cases": conv_results,
        },
    }
