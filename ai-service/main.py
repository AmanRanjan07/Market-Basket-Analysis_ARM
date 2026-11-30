import hmac
import os
from contextlib import asynccontextmanager
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, HTTPException, Header, Query, Depends, Response, UploadFile, File, Form
import json
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

from recommend import recommender
from assistant import assistant
from assistant_engine import AssistantMessageRequest, ProposalValidationRequest, metrics_recorder
from assistant_engine.config import get_gemini_model, get_provider_mode
from assistant_engine.conversation import session_store
from assistant_engine.service import DEFAULT_FOLLOWUP_PROMPTS
from mining.artifacts import ArtifactValidationError
from mining.config import ALLOWED_ALGORITHMS, ALLOWED_DATASETS, validate_algorithm_name, validate_dataset_id
from mining.service import mba_service, format_rule_explanation
from intelligence.artifacts import Phase5ArtifactError
from intelligence.service import intelligence_service
from research_eval.service import research_dashboard_service, validate_dataset_id as validate_research_dataset

INSECURE_PLACEHOLDER_SECRETS = {
    "",
    "smart_grocery_internal_secret_token_987654321",
    "change_me_internal_secret",
    "your_internal_secret_here",
}


def get_configured_internal_key() -> str:
    """Return configured internal shared secret, or empty string if unset/placeholder."""
    key = os.getenv("AI_INTERNAL_KEY", "").strip()
    if key in INSECURE_PLACEHOLDER_SECRETS:
        return ""
    return key


def get_allowed_cors_origins() -> List[str]:
    raw = os.getenv("AI_CORS_ALLOWED_ORIGINS", "http://localhost:8081,http://127.0.0.1:8081")
    return [origin.strip() for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load trusted model artifacts on startup if explicitly enabled."""
    if os.getenv("ALLOW_LEGACY_PICKLE_LOAD", "false").lower() == "true" and not recommender.is_loaded:
        recommender.load()
    yield


app = FastAPI(
    title="BasketIQ AI Service",
    description="BasketIQ intelligent retail AI microservice for recommendations and shopping assistance.",
    version="2.1.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Internal-Secret"],
)


# Security dependency for internal communication with Spring Boot backend
def verify_secret(x_internal_secret: Optional[str] = Header(None)):
    configured_key = get_configured_internal_key()
    if not configured_key:
        raise HTTPException(status_code=503, detail="Internal AI authentication is not configured")
    if x_internal_secret is None or not x_internal_secret.strip():
        raise HTTPException(status_code=401, detail="Missing internal AI authentication header")
    if not hmac.compare_digest(x_internal_secret.strip().encode("utf-8"), configured_key.encode("utf-8")):
        raise HTTPException(status_code=401, detail="Unauthorized internal AI access")
    return True


# --- Request Schemas ---

class CartRecommendationRequest(BaseModel):
    cartProductIds: List[int] = Field(default_factory=list)
    cartSkus: Optional[List[str]] = None
    activeSkus: Optional[List[str]] = None
    datasetId: str = "basketiq_synthetic"
    algorithm: str = "fp_growth"
    limit: Optional[int] = Field(default=4, ge=1, le=20)


class MatchRulesRequest(BaseModel):
    basketItems: List[str] = Field(default_factory=list, max_length=100)
    datasetId: str = "basketiq_synthetic"
    algorithm: str = "fp_growth"
    limit: int = Field(default=20, ge=1, le=100)


class MiningRecommendationRequest(BaseModel):
    basketSkus: List[str] = Field(default_factory=list, max_length=100)
    activeSkus: Optional[List[str]] = Field(default=None, max_length=1000)
    datasetId: str = "basketiq_synthetic"
    algorithm: str = "fp_growth"
    limit: int = Field(default=4, ge=1, le=20)


class RelevanceFeaturesRequest(BaseModel):
    datasetId: str = "basketiq_synthetic"
    canonicalCustomerId: Optional[str] = None
    candidateProductIds: List[str] = Field(default_factory=list, max_length=100)
    contextType: Optional[str] = None
    contextValue: Optional[str] = None


class TemporalContextRequest(BaseModel):
    datasetId: str = "basketiq_synthetic"
    contextType: str = "period"
    contextValue: Optional[str] = None
    limit: int = Field(default=20, ge=1, le=100)


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Dict[str, str]]] = None
    userId: Optional[int] = None


class MealPlanRequest(BaseModel):
    dishName: str
    servings: Optional[int] = 3
    budget: Optional[float] = None
    budgetMode: str = "strict"
    dietaryPreferences: Optional[List[str]] = None
    excludeItems: Optional[List[str]] = None
    userId: Optional[int] = None


class AssistantResetRequest(BaseModel):
    sessionId: Optional[str] = None
    customerScope: str = "guest:anon"


# --- Endpoints ---

@app.get("/health")
def health_check():
    """Minimal public health check endpoint."""
    return {
        "status": "UP",
        "service": "BasketIQ AI Service",
        "model_loaded": recommender.is_loaded,
        "llm_configured": assistant.llm is not None,
    }


@app.get("/recommend/{user_id}")
def get_user_recommendations(
    user_id: int,
    limit: int = Query(5, ge=1, le=20),
    exclude_purchased: bool = Query(False),
    auth: bool = Depends(verify_secret)
):
    """
    Generate personalized grocery recommendations for a user.
    Falls back gracefully to popularity baseline for new users.
    """
    return recommender.recommend_for_user(
        user_id=user_id,
        limit=limit,
        exclude_purchased=exclude_purchased
    )


def _resolve_validated_params(dataset_id: str, algorithm: str):
    try:
        ds = validate_dataset_id(dataset_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    try:
        algo = validate_algorithm_name(algorithm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if ds not in ALLOWED_DATASETS:
        raise HTTPException(status_code=404, detail=f"Unknown dataset '{ds}'")
    return ds, algo


def _load_index_or_http(dataset_id: str, algorithm: str):
    ds, algo = _resolve_validated_params(dataset_id, algorithm)
    try:
        return mba_service.get_index(ds, algo)
    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail=f"Mining artifacts not found for dataset='{ds}' and algorithm='{algo}'",
        )
    except ArtifactValidationError as exc:
        raise HTTPException(status_code=500, detail=f"Artifact schema validation failed: {exc}")


@app.post("/recommend/cart")
@app.post("/recommendations/cart")
def get_cart_recommendations(
    request: CartRecommendationRequest,
    auth: bool = Depends(verify_secret)
):
    """
    Recommend complementary grocery items matching items currently in the cart.
    Uses Phase 4 association rules when cartSkus are supplied; otherwise falls back cleanly
    without fabricated MBA metrics.
    """
    if request.cartSkus:
        ds, algo = _resolve_validated_params(request.datasetId, request.algorithm)
        try:
            active_set = set(request.activeSkus) if request.activeSkus else None
            res = mba_service.recommend(
                basket_items=request.cartSkus,
                dataset_id=ds,
                algorithm=algo,
                limit=request.limit or 4,
                active_skus=active_set,
            )
            return res["recommendations"]
        except FileNotFoundError:
            return []
        except ArtifactValidationError:
            return []

    return recommender.recommend_for_cart(
        cart_product_ids=request.cartProductIds,
        limit=request.limit or 4
    )


@app.get("/recommendations/product")
def get_product_recommendations(
    product_id: int = Query(..., description="Viewed product ID"),
    sku: Optional[str] = Query(None, description="Optional verified BasketIQ SKU"),
    dataset_id: str = Query("basketiq_synthetic"),
    algorithm: str = Query("fp_growth"),
    limit: int = Query(4, ge=1, le=10),
    auth: bool = Depends(verify_secret)
):
    """
    Recommend complementary items for a viewed grocery item.
    Uses genuine Phase 4 association rules when SKU is provided; never fabricates MBA metrics.
    """
    if sku:
        ds, algo = _resolve_validated_params(dataset_id, algorithm)
        try:
            res = mba_service.recommend(basket_items=[sku], dataset_id=ds, algorithm=algo, limit=limit)
            return res["recommendations"]
        except (FileNotFoundError, ArtifactValidationError):
            return []

    return recommender.recommend_for_product(
        product_id=product_id,
        limit=limit
    )


@app.post("/chat")
def chat_with_assistant(
    request: ChatRequest,
    auth: bool = Depends(verify_secret)
):
    """
    Chat endpoint for the LangChain grocery shopping assistant.
    Provides answers, store item grounding, and meal-to-cart plans.
    """
    return assistant.chat(
        message=request.message,
        history=request.history,
        user_id=request.userId
    )


@app.post("/meal-to-cart/plan")
def plan_meal_to_cart(
    request: MealPlanRequest,
    auth: bool = Depends(verify_secret)
):
    """
    Generate structured ingredient list and matching store items for a dish.
    """
    return assistant.plan_meal_ingredients(
        dish_name=request.dishName,
        servings=request.servings or 3,
        budget=request.budget,
        budget_mode=request.budgetMode,
        dietary_preferences=request.dietaryPreferences,
        exclude_items=request.excludeItems,
    )


@app.post("/assistant/message")
def assistant_message(
    request: AssistantMessageRequest,
    auth: bool = Depends(verify_secret),
):
    """Unified multi-turn, catalogue-grounded Phase 8 BasketIQ Assistant endpoint."""
    return assistant._get_service().handle_message(request).model_dump(mode="json")


@app.post("/assistant/proposal/validate")
def assistant_validate_proposal(
    request: ProposalValidationRequest,
    auth: bool = Depends(verify_secret),
):
    """Re-verify draft shopping proposal prices, stock, and active flags against live catalogue."""
    return assistant._get_service().validate_proposal(request).model_dump(mode="json")


@app.post("/assistant/reset")
def assistant_reset(
    request: AssistantResetRequest,
    auth: bool = Depends(verify_secret),
):
    """Reset bounded multi-turn conversation state cleanly for the verified session owner."""
    session = session_store.reset(request.sessionId, request.customerScope)
    return {
        "sessionId": session.session_id,
        "reset": True,
        "followUpPrompts": DEFAULT_FOLLOWUP_PROMPTS,
    }


@app.get("/assistant/capabilities")
def assistant_capabilities(auth: bool = Depends(verify_secret)):
    """Return non-sensitive assistant capabilities, supported intents, and prompt examples."""
    return {
        "brand": "BasketIQ Shopping Assistant",
        "configuredProviderMode": get_provider_mode(),
        "llmConfigured": assistant.llm is not None,
        "configuredModel": get_gemini_model() if assistant.llm is not None else "deterministic-offline",
        "freeDeliveryThreshold": 500.0,
        "standardDeliveryFee": 40.0,
        "suggestedPrompts": DEFAULT_FOLLOWUP_PROMPTS,
        "supportedCapabilities": [
            "Single & multi-meal to cart planning with unit/pack sizing",
            "Budget optimization aligned with checkout delivery charges",
            "Indian grocery synonym normalization & food-safety guards",
            "Side-by-side product price & stock comparisons",
            "Dietary & pantry staple filtering across turns",
            "Enhanced MBA smart basket additions with explanations",
        ],
    }


@app.get("/assistant/metrics")
def assistant_metrics(auth: bool = Depends(verify_secret)):
    """Privacy-preserving Phase 8 observability metrics (zero prompts, secrets, or PII)."""
    return metrics_recorder.snapshot()


@app.get("/model/info")
def model_info(auth: bool = Depends(verify_secret)):
    """Return active Phase 4 MBA engine overview plus separate legacy LightFM status."""
    return {
        "model_type": "BasketIQ Phase 4 MBA Engine (FP-Growth & ECLAT)",
        "active_algorithms": list(ALLOWED_ALGORITHMS),
        "available_datasets": mba_service.available_models(),
        "legacy_lightfm": {
            "is_loaded": recommender.is_loaded,
            "metrics": recommender.metrics,
            "users": len(recommender.user_to_idx),
            "items": len(recommender.item_to_idx),
            "note": "Auxiliary legacy collaborative model only; never emits association rules.",
        },
        "is_loaded": recommender.is_loaded,
    }


@app.get("/mining/algorithms")
def mining_algorithms(auth: bool = Depends(verify_secret)):
    """List supported Phase 4 mining algorithms and prepared artifact availability."""
    return {
        "algorithms": list(ALLOWED_ALGORITHMS),
        "datasets": mba_service.available_models(),
    }


@app.get("/mining/metadata")
def mining_metadata(
    dataset_id: str = Query("basketiq_synthetic"),
    algorithm: str = Query("fp_growth"),
    auth: bool = Depends(verify_secret),
):
    index = _load_index_or_http(dataset_id, algorithm)
    return index.metadata


@app.get("/mining/frequent-itemsets")
def mining_frequent_itemsets(
    dataset_id: str = Query("basketiq_synthetic"),
    algorithm: str = Query("fp_growth"),
    length: Optional[int] = Query(None, ge=1, le=10),
    search: Optional[str] = Query(None, max_length=100),
    page: int = Query(1, ge=1, le=10000),
    page_size: int = Query(20, ge=1, le=100),
    auth: bool = Depends(verify_secret),
):
    index = _load_index_or_http(dataset_id, algorithm)
    return index.query_itemsets(length=length, search=search, page=page, page_size=page_size)


@app.get("/mining/rules")
def mining_rules(
    dataset_id: str = Query("basketiq_synthetic"),
    algorithm: str = Query("fp_growth"),
    sort_by: str = Query("confidence", pattern="^(confidence|lift|support|leverage)$"),
    descending: bool = Query(True),
    search: Optional[str] = Query(None, max_length=100),
    product_id: Optional[str] = Query(None, max_length=100),
    page: int = Query(1, ge=1, le=10000),
    page_size: int = Query(20, ge=1, le=100),
    auth: bool = Depends(verify_secret),
):
    index = _load_index_or_http(dataset_id, algorithm)
    return index.query_rules(
        sort_by=sort_by,
        descending=descending,
        search=search,
        product_id=product_id,
        page=page,
        page_size=page_size,
    )


@app.get("/mining/rules/{rule_id}")
def mining_rule_by_id(
    rule_id: str,
    dataset_id: str = Query("basketiq_synthetic"),
    algorithm: str = Query("fp_growth"),
    auth: bool = Depends(verify_secret),
):
    index = _load_index_or_http(dataset_id, algorithm)
    rule = index.get_rule(rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail=f"Rule '{rule_id}' not found")
    return {
        **rule,
        "explanation": format_rule_explanation(rule, index.metadata),
    }


@app.post("/mining/match-rules")
def mining_match_rules(
    request: MatchRulesRequest,
    auth: bool = Depends(verify_secret),
):
    ds, algo = _resolve_validated_params(request.datasetId, request.algorithm)
    index = _load_index_or_http(ds, algo)
    canonical = mba_service.resolve_canonical_ids(ds, request.basketItems)
    matched = index.match_basket(canonical)[: request.limit]
    return {
        "datasetId": ds,
        "algorithm": algo,
        "isSynthetic": bool(index.metadata.get("is_synthetic", True)),
        "matchedCount": len(matched),
        "rules": [
            {**r, "explanation": format_rule_explanation(r, index.metadata)}
            for r in matched
        ],
    }


@app.post("/mining/recommendations")
def mining_recommendations(
    request: MiningRecommendationRequest,
    auth: bool = Depends(verify_secret),
):
    ds, algo = _resolve_validated_params(request.datasetId, request.algorithm)
    try:
        active_set = set(request.activeSkus) if request.activeSkus else None
        return mba_service.recommend(
            basket_items=request.basketSkus,
            dataset_id=ds,
            algorithm=algo,
            limit=request.limit,
            active_skus=active_set,
        )
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Mining artifacts missing for dataset='{ds}', algorithm='{algo}'")
    except ArtifactValidationError as exc:
        raise HTTPException(status_code=500, detail=f"Artifact schema validation failed: {exc}")


# --- Phase 5 Customer & Temporal Intelligence Endpoints ---

def _validate_phase5_ds(dataset_id: str) -> str:
    try:
        ds = validate_dataset_id(dataset_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if ds not in ALLOWED_DATASETS:
        raise HTTPException(status_code=404, detail=f"Unknown dataset '{ds}'")
    return ds


def _call_phase5(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Phase5ArtifactError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/intelligence/metadata")
def intelligence_metadata(
    dataset_id: str = Query("basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_metadata, ds)


@app.get("/intelligence/segments")
def intelligence_segments(
    dataset_id: str = Query("basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_segments, ds)


@app.get("/intelligence/segment/{segment_id}")
def intelligence_segment_detail(
    segment_id: str,
    dataset_id: str = Query("basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_segment_detail, ds, segment_id)


@app.get("/intelligence/clusters")
def intelligence_clusters(
    dataset_id: str = Query("basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_clusters, ds)


@app.get("/intelligence/customer-profile/{canonical_customer_id}")
def intelligence_customer_profile(
    canonical_customer_id: str,
    dataset_id: str = Query("basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_customer_profile, ds, canonical_customer_id)


@app.get("/intelligence/temporal-summary")
def intelligence_temporal_summary(
    dataset_id: str = Query("basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_temporal_summary, ds)


@app.get("/intelligence/temporal-products")
def intelligence_temporal_products(
    dataset_id: str = Query("basketiq_synthetic"),
    context_type: str = Query("period"),
    context_value: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(dataset_id)
    return _call_phase5(intelligence_service.get_temporal_products, ds, context_type, context_value, limit)


@app.post("/intelligence/relevance-features")
def intelligence_relevance_features(
    request: RelevanceFeaturesRequest,
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(request.datasetId)
    return _call_phase5(
        intelligence_service.compute_candidate_relevance,
        ds,
        request.canonicalCustomerId,
        request.candidateProductIds,
        request.contextType,
        request.contextValue,
    )


@app.post("/intelligence/context-features")
def intelligence_context_features(
    request: TemporalContextRequest,
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase5_ds(request.datasetId)
    return _call_phase5(
        intelligence_service.get_temporal_products,
        ds,
        request.contextType,
        request.contextValue,
        request.limit,
    )


# ==============================================================================
# PHASE 6 — ENHANCED MBA & COMPOSITE BUSINESS VALUE SCORE (BVS) ENDPOINTS
# ==============================================================================
from enhanced_mba.artifacts import Phase6ArtifactError, validate_dataset_id as _validate_phase6_ds  # noqa: E402
from enhanced_mba.service import enhanced_mba_service  # noqa: E402


class EnhancedRecommendRequest(BaseModel):
    datasetId: str = "basketiq_synthetic"
    basketItems: List[str] = Field(default_factory=list, max_length=50)
    customerId: Optional[str] = None
    contextKey: Optional[str] = None
    mode: str = "enhanced_mba"
    weightProfile: str = "balanced"
    customWeights: Optional[Dict[str, float]] = None
    limit: int = Field(default=4, ge=1, le=20)
    includeAdminBreakdown: bool = False
    activeSkus: Optional[List[str]] = None
    liveCustomerHistory: Optional[Dict[str, Any]] = None


class EnhancedCompareRequest(BaseModel):
    datasetId: str = "basketiq_synthetic"
    basketItems: List[str] = Field(default_factory=list, max_length=50)
    customerId: Optional[str] = None
    contextKey: Optional[str] = None
    weightProfile: str = "balanced"
    customWeights: Optional[Dict[str, float]] = None
    limit: int = Field(default=6, ge=1, le=20)


class EnhancedExplainRequest(BaseModel):
    datasetId: str = "basketiq_synthetic"
    basketItems: List[str] = Field(default_factory=list, max_length=50)
    targetItem: str
    customerId: Optional[str] = None
    contextKey: Optional[str] = None
    weightProfile: str = "balanced"
    includeAdminBreakdown: bool = False


def _call_phase6(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except (Phase6ArtifactError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/enhanced-mba/metadata")
def enhanced_mba_metadata(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase6_ds(datasetId)
    return _call_phase6(enhanced_mba_service.get_metadata, ds)


@app.get("/enhanced-mba/configurations")
def enhanced_mba_configurations(auth: bool = Depends(verify_secret)):
    return _call_phase6(enhanced_mba_service.get_configurations)


@app.get("/enhanced-mba/validation-summary")
def enhanced_mba_validation_summary(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase6_ds(datasetId)
    return _call_phase6(enhanced_mba_service.get_validation_summary, ds)


@app.get("/enhanced-mba/stability-summary")
def enhanced_mba_stability_summary(
    datasetId: str = Query(default="basketiq_synthetic"),
    limit: int = Query(default=50, ge=1, le=200),
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase6_ds(datasetId)
    return _call_phase6(enhanced_mba_service.get_stability_summary, ds, limit)


@app.post("/enhanced-mba/recommend")
def enhanced_mba_recommend(
    request: EnhancedRecommendRequest,
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase6_ds(request.datasetId)
    active_set = set(request.activeSkus) if request.activeSkus is not None else None
    return _call_phase6(
        enhanced_mba_service.recommend,
        dataset_id=ds,
        basket_items=request.basketItems,
        customer_id=request.customerId,
        context_key=request.contextKey,
        mode=request.mode,
        weight_profile=request.weightProfile,
        custom_weights=request.customWeights,
        limit=request.limit,
        include_admin_breakdown=request.includeAdminBreakdown,
        active_skus=active_set,
        live_customer_history=request.liveCustomerHistory,
    )


@app.post("/enhanced-mba/compare")
def enhanced_mba_compare(
    request: EnhancedCompareRequest,
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase6_ds(request.datasetId)
    return _call_phase6(
        enhanced_mba_service.compare_traditional_vs_enhanced,
        dataset_id=ds,
        basket_items=request.basketItems,
        customer_id=request.customerId,
        context_key=request.contextKey,
        weight_profile=request.weightProfile,
        custom_weights=request.customWeights,
        limit=request.limit,
    )


@app.post("/enhanced-mba/explain")
def enhanced_mba_explain(
    request: EnhancedExplainRequest,
    auth: bool = Depends(verify_secret),
):
    ds = _validate_phase6_ds(request.datasetId)
    return _call_phase6(
        enhanced_mba_service.explain_recommendation,
        dataset_id=ds,
        basket_items=request.basketItems,
        target_item=request.targetItem,
        customer_id=request.customerId,
        context_key=request.contextKey,
        weight_profile=request.weightProfile,
        include_admin_breakdown=request.includeAdminBreakdown,
    )


# --- Phase 9: Retail Intelligence Dashboard & Research Laboratory ---


class BvsLabSimulateRequest(BaseModel):
    datasetId: str = "basketiq_synthetic"
    basketItems: List[str] = Field(default_factory=list, max_length=50)
    customerId: Optional[str] = None
    contextKey: Optional[str] = None
    weightProfile: str = "balanced"
    customWeights: Optional[Dict[str, float]] = None
    limit: int = Field(default=6, ge=1, le=20)


def _call_phase9(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/analytics/overview")
def analytics_overview(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(research_dashboard_service.get_overview, ds)


@app.get("/analytics/data-quality")
def analytics_data_quality(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(research_dashboard_service.get_data_quality, ds)


@app.get("/analytics/rules")
def analytics_rules(
    datasetId: str = Query(default="basketiq_synthetic"),
    algorithm: str = Query(default="fpgrowth"),
    search: str = Query(default=""),
    category: str = Query(default="ALL"),
    minSupport: float = Query(default=0.0, ge=0.0, le=1.0),
    minConfidence: float = Query(default=0.0, ge=0.0, le=1.0),
    minLift: float = Query(default=0.0, ge=0.0),
    antecedentLen: Optional[int] = Query(default=None, ge=1, le=10),
    consequentLen: Optional[int] = Query(default=None, ge=1, le=10),
    sortBy: str = Query(default="lift"),
    page: int = Query(default=1, ge=1, le=500),
    pageSize: int = Query(default=25, ge=1, le=100),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(
        research_dashboard_service.get_rules_filtered,
        dataset_id=ds,
        algorithm=algorithm,
        search=search,
        category=category,
        min_support=minSupport,
        min_confidence=minConfidence,
        min_lift=minLift,
        antecedent_len=antecedentLen,
        consequent_len=consequentLen,
        sort_by=sortBy,
        page=page,
        page_size=pageSize,
    )


@app.get("/analytics/network")
def analytics_network(
    datasetId: str = Query(default="basketiq_synthetic"),
    algorithm: str = Query(default="fpgrowth"),
    productFilter: str = Query(default=""),
    category: str = Query(default="ALL"),
    minConfidence: float = Query(default=0.25, ge=0.0, le=1.0),
    minLift: float = Query(default=1.2, ge=0.0),
    maxEdges: int = Query(default=35, ge=1, le=60),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(
        research_dashboard_service.get_association_network,
        dataset_id=ds,
        algorithm=algorithm,
        product_filter=productFilter,
        category=category,
        min_confidence=minConfidence,
        min_lift=minLift,
        max_edges=maxEdges,
    )


@app.get("/analytics/itemsets")
def analytics_itemsets(
    datasetId: str = Query(default="basketiq_synthetic"),
    algorithm: str = Query(default="fpgrowth"),
    length: Optional[int] = Query(default=None, ge=1, le=10),
    search: str = Query(default=""),
    limit: int = Query(default=100, ge=1, le=300),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(
        research_dashboard_service.get_itemsets_and_benchmarks,
        dataset_id=ds,
        algorithm=algorithm,
        length=length,
        search=search,
        limit=limit,
    )


@app.get("/analytics/customers")
def analytics_customers(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(research_dashboard_service.get_customer_analytics, ds)


@app.get("/analytics/temporal")
def analytics_temporal(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    return _call_phase9(research_dashboard_service.get_temporal_analytics, ds)


@app.get("/analytics/bvs-lab/context-options")
def analytics_bvs_lab_context_options(
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    return _call_phase9(research_dashboard_service.get_bvs_lab_context_options, datasetId)


@app.post("/analytics/bvs-lab/simulate")
def analytics_bvs_lab_simulate(
    request: BvsLabSimulateRequest,
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, request.datasetId)
    return _call_phase9(
        research_dashboard_service.simulate_bvs_lab,
        dataset_id=ds,
        basket_items=request.basketItems,
        customer_id=request.customerId,
        context_key=request.contextKey,
        weight_profile=request.weightProfile,
        custom_weights=request.customWeights,
        limit=request.limit,
    )


@app.get("/analytics/research-evaluation")
def analytics_research_evaluation(auth: bool = Depends(verify_secret)):
    return _call_phase9(research_dashboard_service.get_research_evaluation)


@app.get("/analytics/assistant-evaluation")
def analytics_assistant_evaluation(auth: bool = Depends(verify_secret)):
    return _call_phase9(research_dashboard_service.get_assistant_evaluation)


@app.get("/analytics/export")
def analytics_export(
    type: str = Query(default="research-summary"),
    datasetId: str = Query(default="basketiq_synthetic"),
    auth: bool = Depends(verify_secret),
):
    ds = _call_phase9(validate_research_dataset, datasetId)
    filename, media_type, content = _call_phase9(
        research_dashboard_service.build_export_payload,
        export_type=type,
        dataset_id=ds,
    )
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


from operational_lifecycle import OperationalModelManager

operational_model_manager = OperationalModelManager()


@app.get("/operational/status")
def operational_status(auth: bool = Depends(verify_secret)):
    return operational_model_manager.get_status()


@app.post("/operational/refresh")
def operational_refresh(
    minSupport: float = Query(default=0.05, ge=0.001, le=0.5),
    minConfidence: float = Query(default=0.20, ge=0.01, le=1.0),
    auth: bool = Depends(verify_secret),
):
    return operational_model_manager.refresh(min_support=minSupport, min_confidence=minConfidence)


@app.post("/operational/rollback")
def operational_rollback(auth: bool = Depends(verify_secret)):
    return operational_model_manager.rollback()


# ---------------------------------------------------------------------------
# Phase 14.2: Interactive Market Basket Analysis Research Lab (Stages A-G)
# ---------------------------------------------------------------------------
import research_lab as rl_service


class ResearchLabMineRequest(BaseModel):
    algorithm: str = Field(default="both")
    minSupport: float = Field(default=0.15, gt=0.0, le=1.0)
    minConfidence: float = Field(default=0.40, ge=0.0, le=1.0)
    minLift: float = Field(default=1.0, ge=0.0)
    maxItemsetSize: int = Field(default=3, ge=2, le=5)
    maxAntecedentSize: int = Field(default=2, ge=1, le=4)


class ResearchLabRecommendRequest(BaseModel):
    basketItems: List[str] = Field(..., min_length=1)
    customerId: Optional[str] = None
    timePeriod: Optional[str] = None
    weightProfile: str = Field(default="balanced")
    customWeights: Optional[Dict[str, float]] = None
    topK: int = Field(default=8, ge=1, le=20)


@app.get("/research-lab/template")
def research_lab_template(auth: bool = Depends(verify_secret)):
    content = rl_service.get_csv_template_bytes()
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="basketiq_research_lab_template.csv"'},
    )


@app.post("/research-lab/inspect-csv")
async def research_lab_inspect_csv(
    file: UploadFile = File(...),
    auth: bool = Depends(verify_secret),
):
    raw = await file.read(rl_service.MAX_UPLOAD_BYTES + 1)
    try:
        return rl_service.inspect_csv_upload(raw, file.filename or "uploaded.csv")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.post("/research-lab/sessions")
async def research_lab_create_session(
    datasetId: str = Form(default="classroom_demo"),
    columnMappingJson: Optional[str] = Form(default=None),
    file: Optional[UploadFile] = File(default=None),
    auth: bool = Depends(verify_secret),
):
    try:
        mapping = json.loads(columnMappingJson) if columnMappingJson else None
        raw = await file.read(rl_service.MAX_UPLOAD_BYTES + 1) if file is not None else None
        fname = file.filename if file is not None else None
        return rl_service.create_session_from_dataset(
            dataset_id=datasetId,
            csv_bytes=raw,
            filename=fname,
            column_mapping=mapping,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/research-lab/sessions/{session_id}/eda")
def research_lab_eda(session_id: str, auth: bool = Depends(verify_secret)):
    try:
        return rl_service.compute_session_eda(session_id)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404 if isinstance(exc, FileNotFoundError) else 400, detail=str(exc))


@app.post("/research-lab/sessions/{session_id}/mine")
def research_lab_mine(
    session_id: str,
    req: ResearchLabMineRequest,
    auth: bool = Depends(verify_secret),
):
    try:
        return rl_service.run_session_mining(
            session_id=session_id,
            algorithm=req.algorithm,
            min_support=req.minSupport,
            min_confidence=req.minConfidence,
            min_lift=req.minLift,
            max_itemset_size=req.maxItemsetSize,
            max_antecedent_size=req.maxAntecedentSize,
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404 if isinstance(exc, FileNotFoundError) else 400, detail=str(exc))


@app.get("/research-lab/sessions/{session_id}/intelligence")
def research_lab_intelligence(session_id: str, auth: bool = Depends(verify_secret)):
    try:
        return rl_service.compute_session_intelligence(session_id)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404 if isinstance(exc, FileNotFoundError) else 400, detail=str(exc))


@app.post("/research-lab/sessions/{session_id}/recommend")
def research_lab_recommend(
    session_id: str,
    req: ResearchLabRecommendRequest,
    auth: bool = Depends(verify_secret),
):
    try:
        return rl_service.generate_session_recommendations(
            session_id=session_id,
            basket_items=req.basketItems,
            customer_id=req.customerId,
            time_period=req.timePeriod,
            weight_profile=req.weightProfile,
            custom_weights=req.customWeights,
            top_k=req.topK,
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404 if isinstance(exc, FileNotFoundError) else 400, detail=str(exc))


@app.get("/research-lab/sessions/{session_id}/export")
def research_lab_export(
    session_id: str,
    type: str = Query(default="manifest_json"),
    auth: bool = Depends(verify_secret),
):
    try:
        content, media_type, filename = rl_service.build_export_payload(session_id, type)
        return Response(
            content=content,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=404 if isinstance(exc, FileNotFoundError) else 400, detail=str(exc))


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("AI_HOST", "127.0.0.1")
    port = int(os.getenv("AI_PORT", 8000))
    uvicorn.run("main:app", host=host, port=port, reload=False)
