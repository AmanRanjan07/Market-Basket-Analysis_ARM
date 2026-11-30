"""Unified Phase 8 BasketIQ Assistant Orchestrator."""

from __future__ import annotations

import time
from decimal import Decimal
from typing import Callable, Dict, List, Optional, Set

from .budget import evaluate_budget, optimize_lines_for_budget
from .config import get_gemini_model
from .conversation import ConversationSession, session_store
from .matching import aggregate_demands, match_ingredient, search_catalogue_products
from .mba_bridge import explain_sku_recommendation, get_smart_basket_additions
from .normalization import resolve_concept
from .observability import metrics_recorder
from .proposals import build_proposal_from_lines, validate_proposal_against_catalogue
from .providers import ProviderOrchestrator
from .recipes import CURATED_RECIPES, find_all_curated_dishes, parse_generic_dish_demands, scale_recipe_specs
from .schemas import (
    AssistantIntent,
    AssistantMessageRequest,
    AssistantResponse,
    CatalogProductSummary,
    IngredientDemand,
    MatchedIngredientLine,
    MealPlanSummary,
    ProposalValidationRequest,
    ShoppingProposal,
    ToolCallTrace,
)
from .security import inspect_user_message, sanitize_output_text
from .substitutions import find_safe_substitutes
from .tools import AllowlistedToolRegistry

DEFAULT_FOLLOWUP_PROMPTS = [
    "Plan Paneer Butter Masala for 4 people under ₹500",
    "I already have salt, turmeric, and cooking oil",
    "Compare aged basmati rice vs sona masoori rice",
    "What healthy high-protein veg breakfast fits under ₹350?",
    "What smart additions go well with my basket?",
]


class BasketIQAssistantService:
    """Grounded, deterministic, security-hardened retail shopping assistant."""

    def __init__(
        self,
        *,
        catalogue_fetcher: Optional[Callable[[], List[CatalogProductSummary]]] = None,
        legacy_search_hook: Optional[Callable[[str, int], List[Dict]]] = None,
        llm_client: object = None,
    ) -> None:
        self.tools = AllowlistedToolRegistry(
            catalogue_fetcher=catalogue_fetcher,
            legacy_search_hook=legacy_search_hook,
        )
        self.providers = ProviderOrchestrator(llm_client=llm_client)

    def handle_message(
        self,
        request: AssistantMessageRequest,
        *,
        catalogue_override: Optional[List[CatalogProductSummary]] = None,
    ) -> AssistantResponse:
        t0 = time.perf_counter()
        customer_scope = request.customerScope or request.customerId or "guest:anon"
        session = session_store.get_or_create(request.sessionId, customer_scope)

        allowed, cleaned_msg, block_reason = inspect_user_message(request.message)
        if not allowed:
            dur = round((time.perf_counter() - t0) * 1000, 2)
            metrics_recorder.record_request(
                intent=AssistantIntent.POLICY_BLOCKED.value,
                provider_mode="offline",
                latency_ms=dur,
                is_fallback=False,
                safety_blocked=True,
                tool_names=[],
            )
            return AssistantResponse(
                sessionId=session.session_id,
                reply=block_reason,
                intent=AssistantIntent.POLICY_BLOCKED,
                providerMode="offline",
                providerModel="safety-guard",
                latencyMs=dur,
                safetyBlocked=True,
                followUpPrompts=DEFAULT_FOLLOWUP_PROMPTS[:4],
                warnings=[block_reason],
            )

        effective_history = request.history if request.history is not None else session.history
        prov = self.providers.generate_plan(
            cleaned_msg,
            requested_mode=request.providerMode,
            mock_scenario=request.mockScenario,
            history=effective_history,
            session_dishes=session.active_dishes,
            session_servings=request.servings or session.servings,
            session_budget=request.budget or session.budget,
            has_active_proposal=bool(session.active_ingredients or session.active_dishes),
        )
        plan = prov.plan
        traces: List[ToolCallTrace] = []

        # Merge request overrides cleanly
        servings = request.servings or plan.servings or session.servings or 3
        budget = request.budget if request.budget is not None else (plan.budget if plan.budget is not None else session.budget)
        budget_mode = request.budgetMode or plan.budgetMode or session.budget_mode or "strict"
        dietary = sorted(set((request.dietaryPreferences or []) + (plan.dietaryPreferences or []) + session.dietary_preferences))

        # Apply new exclusions to session memory
        for excl in plan.excludeItems:
            canonical_ex, _ = resolve_concept(excl)
            session.excluded_concepts.add(canonical_ex)
        if plan.pruneOptional:
            session.prune_optional = True

        # Determine search query hints for backward-compatible legacy search hook
        query_hints = list(plan.targetProductTerms)
        if not query_hints and plan.ingredients:
            query_hints = [ing.name for ing in plan.ingredients]
        if not query_hints:
            query_hints = [w for w in cleaned_msg.split() if len(w) > 2][:4]

        catalogue, cat_trace = self.tools.fetch_catalogue(
            queries_hint=query_hints,
            catalogue_override=catalogue_override,
        )
        traces.append(cat_trace)

        intent = plan.intent
        products: List[CatalogProductSummary] = []
        comparison_rows: List[Dict] = []
        meal_plan_summary: Optional[MealPlanSummary] = None
        proposal: Optional[ShoppingProposal] = None
        smart_additions = []
        warnings: List[str] = []
        if prov.is_fallback and prov.fallback_reason:
            warnings.append(prov.fallback_reason)

        reply_text = sanitize_output_text(plan.assistantSummary)

        # --- INTENT ROUTING ---
        meal_intents = {
            AssistantIntent.MEAL_TO_CART_SINGLE,
            AssistantIntent.MEAL_TO_CART_MULTI,
            AssistantIntent.BUDGET_MEAL_PLANNING,
            AssistantIntent.BUDGET_OPTIMIZATION,
            AssistantIntent.PANTRY_EXCLUSION_REFINEMENT,
            AssistantIntent.SERVINGS_SCALING,
            AssistantIntent.DIETARY_PREFERENCE_PLANNING,
            AssistantIntent.PROPOSAL_REVISION_CONFIRMATION,
        }

        if intent == AssistantIntent.GREETING_CAPABILITIES:
            reply_text = (
                "Welcome to BasketIQ Shopping Assistant! Ask me to plan Indian meals with live pack pricing, "
                "optimize baskets under a ₹ budget, compare products, substitute out-of-stock items, "
                "or suggest smart additions using Enhanced MBA."
            )
            smart_additions, mba_trace = get_smart_basket_additions(
                basket_skus=request.cartSkus,
                catalogue=catalogue,
                customer_id=request.customerId,
                limit=3,
            )
            traces.append(mba_trace)

        elif intent in meal_intents:
            demands = self._resolve_session_demands(plan, session, servings)
            session.servings = servings
            session.budget = budget
            session.budget_mode = budget_mode
            session.dietary_preferences = dietary

            if session.prune_optional:
                demands = [d for d in demands if d.required]

            meal_plan_summary, proposal = self._ground_meal_plan(
                dish_names=session.active_dishes or plan.dishes or ["Custom Meal Plan"],
                demands=demands,
                servings=servings,
                budget=budget,
                budget_mode=budget_mode,
                dietary=dietary,
                excluded_concepts=session.excluded_concepts,
                catalogue=catalogue,
                optimize_if_over=(budget is not None),
            )
            session.active_proposal = proposal
            proposal_skus = [it.sku for it in proposal.items if it.sku]
            basket_for_mba = list(dict.fromkeys(list(request.cartSkus) + proposal_skus))
            smart_additions, mba_trace = get_smart_basket_additions(
                basket_skus=basket_for_mba,
                catalogue=catalogue,
                exclude_skus=set(proposal_skus),
                customer_id=request.customerId,
                limit=3,
            )
            traces.append(mba_trace)

            matched_ct = sum(1 for l in meal_plan_summary.ingredients if l.matchStatus == "MATCHED" and l.selected)
            unmatched_ct = len(meal_plan_summary.unmatchedItems)
            bd = meal_plan_summary.budgetBreakdown
            reply_text = (
                f"Prepared BasketIQ meal plan for {', '.join(meal_plan_summary.dishNames)} ({servings} servings): "
                f"{matched_ct} items matched for ₹{bd.itemsSubtotal:.2f} subtotal"
                + (f" (+ ₹{bd.deliveryFee:.2f} delivery = ₹{bd.totalPayableEstimate:.2f} total payable)." if bd.deliveryFee > 0 else " (Free delivery eligible!).")
            )
            if bd.budgetWarning:
                reply_text += f" Still exceeds your ₹{bd.budgetTarget:.0f} budget by ₹{bd.budgetDifference:.2f}."
            if unmatched_ct > 0:
                warnings.append(
                    f"Unmatched in catalogue: {', '.join(meal_plan_summary.unmatchedItems)} (not included in total)."
                )

        elif intent == AssistantIntent.PRODUCT_COMPARISON:
            terms = plan.targetProductTerms or [cleaned_msg]
            collected: List[CatalogProductSummary] = []
            for term in terms[:4]:
                hits, st = self.tools.search_products(term, catalogue, dietary_preferences=dietary, limit=2)
                traces.append(st)
                for h in hits:
                    if all(c.sku != h.sku for c in collected):
                        collected.append(h)
            products = collected[:4]
            comparison_rows = [
                {
                    "sku": p.sku,
                    "name": p.name,
                    "brand": p.brand or "BasketIQ",
                    "unit": p.unit,
                    "price": p.price,
                    "stockQuantity": p.stockQuantity,
                    "dietaryTags": p.dietaryTags,
                }
                for p in products
            ]
            if products:
                cheapest = min(products, key=lambda x: x.price)
                reply_text = (
                    f"Compared {len(products)} matching BasketIQ products. "
                    f"Lowest price option: {cheapest.name} ({cheapest.unit}) at ₹{cheapest.price:.2f}."
                )
            else:
                reply_text = "I could not find active in-stock products matching all comparison terms in BasketIQ's current catalogue."

            compared_skus = [p.sku for p in products if p.sku]
            basket_for_mba = list(dict.fromkeys(list(request.cartSkus) + compared_skus))
            smart_additions, mba_trace = get_smart_basket_additions(
                basket_skus=basket_for_mba,
                catalogue=catalogue,
                exclude_skus=set(compared_skus),
                customer_id=request.customerId,
                limit=3,
            )
            traces.append(mba_trace)

        elif intent == AssistantIntent.INGREDIENT_SUBSTITUTION:
            term = (plan.targetProductTerms[0] if plan.targetProductTerms else cleaned_msg)
            products = find_safe_substitutes(
                term,
                catalogue,
                dietary_preferences=dietary,
                max_price=budget,
                limit=4,
            )
            if products:
                names = ", ".join(f"{p.name} (₹{p.price:.2f})" for p in products[:3])
                reply_text = f"Here are safe category-compatible substitutes for '{term}': {names}."
            else:
                reply_text = f"No safe dietary-compatible substitutes were found in stock for '{term}'."

        elif intent in {AssistantIntent.CART_GAP_COMPLETION, AssistantIntent.RECOMMENDATION_EXPLANATION}:
            basket_for_mba = list(dict.fromkeys(list(request.cartSkus) + session.last_products_skus))
            smart_additions, mba_trace = get_smart_basket_additions(
                basket_skus=basket_for_mba,
                catalogue=catalogue,
                customer_id=request.customerId,
                limit=4,
            )
            traces.append(mba_trace)
            if smart_additions:
                top = smart_additions[0]
                exp = explain_sku_recommendation(
                    basket_skus=basket_for_mba,
                    target_sku=top.product.sku or "",
                    customer_id=request.customerId,
                )
                reply_text = (
                    f"Based on BasketIQ Enhanced MBA ({top.modeUsed}), top complementary pick is "
                    f"{top.product.name} (₹{top.product.price:.2f}). {exp or top.whyThis}"
                )
            else:
                reply_text = "Add a few items to your basket or start a meal plan so BasketIQ Enhanced MBA can rank complementary pairings."

        else:
            # PRODUCT_SEARCH / AVAILABILITY_PRICE_CHECK
            term = plan.targetProductTerms[0] if plan.targetProductTerms else cleaned_msg
            products, st = self.tools.search_products(term, catalogue, dietary_preferences=dietary, limit=4)
            traces.append(st)
            if budget is not None:
                products = [p for p in products if p.price <= budget]
            session.last_products_skus = [p.sku for p in products if p.sku]
            if products:
                top_names = ", ".join(f"{p.name} (₹{p.price:.2f})" for p in products[:3])
                reply_text = f"Found {len(products)} active in-stock options in BasketIQ: {top_names}."
                smart_additions, mba_trace = get_smart_basket_additions(
                    basket_skus=list(dict.fromkeys(list(request.cartSkus) + session.last_products_skus[:2])),
                    catalogue=catalogue,
                    exclude_skus=set(session.last_products_skus),
                    customer_id=request.customerId,
                    limit=2,
                )
                traces.append(mba_trace)
            else:
                reply_text = (
                    f"Welcome to BasketIQ! I could not find an exact active in-stock match for '{term}' "
                    "in our current catalogue, so no invented prices or items were added."
                )

        session.append_turn("user", cleaned_msg)
        session.append_turn("assistant", reply_text)

        dur = round((time.perf_counter() - t0) * 1000, 2)
        matched_stat = (
            sum(1 for l in meal_plan_summary.ingredients if l.matchStatus == "MATCHED")
            if meal_plan_summary
            else len(products)
        )
        unmatched_stat = len(meal_plan_summary.unmatchedItems) if meal_plan_summary else 0
        metrics_recorder.record_request(
            intent=intent.value,
            provider_mode=prov.mode_used,
            latency_ms=dur,
            is_fallback=prov.is_fallback,
            safety_blocked=False,
            tool_names=[t.tool for t in traces],
            matched_count=matched_stat,
            unmatched_count=unmatched_stat,
        )

        return AssistantResponse(
            sessionId=session.session_id,
            reply=sanitize_output_text(reply_text),
            intent=intent,
            providerMode=prov.mode_used,  # type: ignore[arg-type]
            providerModel=prov.model_name,
            isFallback=prov.is_fallback,
            fallbackReason=prov.fallback_reason,
            latencyMs=dur,
            safetyBlocked=False,
            toolCalls=traces,
            products=products,
            comparisonRows=comparison_rows,
            mealPlan=meal_plan_summary,
            proposal=proposal,
            smartAdditions=smart_additions,
            followUpPrompts=self._contextual_followups(meal_plan_summary),
            warnings=warnings,
        )

    def plan_meal_ingredients(
        self,
        *,
        dish_name: str,
        servings: int = 3,
        budget: Optional[float] = None,
        budget_mode: str = "strict",
        dietary_preferences: Optional[List[str]] = None,
        exclude_items: Optional[List[str]] = None,
        catalogue_override: Optional[List[CatalogProductSummary]] = None,
    ) -> MealPlanSummary:
        """Direct structured Meal-to-Cart endpoint handler (grounded & budget-aware)."""
        dishes = find_all_curated_dishes(dish_name) or [dish_name.strip()]
        demands: List[IngredientDemand] = []
        for d in dishes:
            d_key = d.lower()
            if d_key in CURATED_RECIPES:
                demands.extend(scale_recipe_specs(d_key, servings))
            else:
                demands.extend(parse_generic_dish_demands(d, servings))

        excluded_set: Set[str] = {resolve_concept(x)[0] for x in (exclude_items or [])}
        hints = [d.name for d in demands]
        catalogue, _ = self.tools.fetch_catalogue(queries_hint=hints, catalogue_override=catalogue_override)

        summary, _ = self._ground_meal_plan(
            dish_names=[d.title() for d in dishes],
            demands=demands,
            servings=servings,
            budget=budget,
            budget_mode=budget_mode,
            dietary=dietary_preferences or [],
            excluded_concepts=excluded_set,
            catalogue=catalogue,
            optimize_if_over=(budget is not None),
        )
        return summary

    def validate_proposal(
        self,
        req: ProposalValidationRequest,
        *,
        catalogue_override: Optional[List[CatalogProductSummary]] = None,
    ) -> ShoppingProposal:
        catalogue, _ = self.tools.fetch_catalogue(catalogue_override=catalogue_override)
        return validate_proposal_against_catalogue(
            req.items,
            catalogue,
            budget_target=req.budget,
            budget_mode=req.budgetMode,
            proposal_id=req.proposalId,
        )

    def _resolve_session_demands(
        self,
        plan,
        session: ConversationSession,
        servings: int,
    ) -> List[IngredientDemand]:
        if plan.dishes:
            new_demands: List[IngredientDemand] = []
            used_plan_ingredients = False
            for d in plan.dishes:
                d_key = d.lower()
                if plan.ingredients and not used_plan_ingredients and d_key not in CURATED_RECIPES:
                    new_demands.extend(plan.ingredients)
                    used_plan_ingredients = True
                elif d_key in CURATED_RECIPES:
                    new_demands.extend(scale_recipe_specs(d_key, servings))
                elif not plan.ingredients:
                    new_demands.extend(parse_generic_dish_demands(d, servings))
            if not new_demands and plan.ingredients:
                new_demands = list(plan.ingredients)
            session.active_dishes = plan.dishes
            session.active_ingredients = new_demands
            return new_demands

        if session.active_dishes:
            scaled: List[IngredientDemand] = []
            for d in session.active_dishes:
                d_key = d.lower()
                if d_key in CURATED_RECIPES:
                    scaled.extend(scale_recipe_specs(d_key, servings))
            if scaled:
                session.active_ingredients = scaled
                return scaled

        if session.active_ingredients and servings != session.servings and session.servings > 0:
            ratio = servings / float(session.servings)
            rescaled = []
            for ing in session.active_ingredients:
                if ing.quantityValue is not None:
                    new_val = round(ing.quantityValue * ratio, 2)
                    unit = ing.quantityUnit or ""
                    disp = f"{int(new_val) if float(new_val).is_integer() else new_val} {unit}".strip()
                    rescaled.append(ing.model_copy(update={"quantityValue": new_val, "displayQuantity": disp}))
                else:
                    rescaled.append(ing)
            session.active_ingredients = rescaled
            return rescaled

        if plan.ingredients:
            session.active_ingredients = list(plan.ingredients)
            return list(plan.ingredients)

        return list(session.active_ingredients)

    def _ground_meal_plan(
        self,
        *,
        dish_names: List[str],
        demands: List[IngredientDemand],
        servings: int,
        budget: Optional[float],
        budget_mode: str,
        dietary: List[str],
        excluded_concepts: Set[str],
        catalogue: List[CatalogProductSummary],
        optimize_if_over: bool,
    ) -> tuple[MealPlanSummary, ShoppingProposal]:
        merged = aggregate_demands(demands)
        lines: List[MatchedIngredientLine] = [
            match_ingredient(
                dem,
                catalogue,
                dietary_preferences=dietary,
                excluded_concepts=excluded_concepts,
                default_packs=1,
            )
            for dem in merged
        ]

        if optimize_if_over and budget is not None:
            lines, bd = optimize_lines_for_budget(lines, budget, budget_mode)
        else:
            bd = evaluate_budget(lines, budget, budget_mode)

        unmatched = [l.ingredientName for l in lines if l.matchStatus in {"UNMATCHED", "OUT_OF_STOCK"}]
        notes: List[str] = [
            f"Estimated items subtotal for {servings} servings of {', '.join(dish_names)} is Rs.{bd.itemsSubtotal:.2f} "
            f"(delivery Rs.{bd.deliveryFee:.2f}, total Rs.{bd.totalPayableEstimate:.2f})."
        ]
        notes.extend(bd.optimizationNotes)
        if unmatched:
            notes.append(f"Excluded unmatched/out-of-stock items: {', '.join(unmatched)}.")

        summary = MealPlanSummary(
            dishName=" + ".join(dish_names),
            dishNames=dish_names,
            servings=servings,
            budget=budget,
            budgetMode="flexible" if budget_mode == "flexible" else "strict",
            estimatedCost=bd.itemsSubtotal,
            deliveryFee=bd.deliveryFee,
            totalPayableEstimate=bd.totalPayableEstimate,
            budgetWarning=bd.budgetWarning,
            budgetDifference=bd.budgetDifference,
            budgetBreakdown=bd,
            ingredients=lines,
            notes=notes,
            unmatchedItems=unmatched,
        )
        proposal = build_proposal_from_lines(
            title=f"{' & '.join(dish_names)} ({servings} servings)",
            dish_names=dish_names,
            servings=servings,
            lines=lines,
            budget_breakdown=bd,
        )
        return summary, proposal

    @staticmethod
    def _contextual_followups(meal_plan: Optional[MealPlanSummary]) -> List[str]:
        if meal_plan:
            return [
                "I already have salt, turmeric, and oil",
                "Make it for 5 people",
                "Remove the optional items",
                "Keep it under ₹400",
            ]
        return DEFAULT_FOLLOWUP_PROMPTS[:4]
