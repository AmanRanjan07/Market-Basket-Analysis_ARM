"""Strictly validated Pydantic schemas for the BasketIQ Phase 8 Assistant Engine."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class AssistantIntent(str, Enum):
    PRODUCT_SEARCH = "PRODUCT_SEARCH"
    PRODUCT_COMPARISON = "PRODUCT_COMPARISON"
    AVAILABILITY_PRICE_CHECK = "AVAILABILITY_PRICE_CHECK"
    INGREDIENT_SUBSTITUTION = "INGREDIENT_SUBSTITUTION"
    MEAL_TO_CART_SINGLE = "MEAL_TO_CART_SINGLE"
    MEAL_TO_CART_MULTI = "MEAL_TO_CART_MULTI"
    BUDGET_MEAL_PLANNING = "BUDGET_MEAL_PLANNING"
    BUDGET_OPTIMIZATION = "BUDGET_OPTIMIZATION"
    PANTRY_EXCLUSION_REFINEMENT = "PANTRY_EXCLUSION_REFINEMENT"
    SERVINGS_SCALING = "SERVINGS_SCALING"
    CART_GAP_COMPLETION = "CART_GAP_COMPLETION"
    RECOMMENDATION_EXPLANATION = "RECOMMENDATION_EXPLANATION"
    DIETARY_PREFERENCE_PLANNING = "DIETARY_PREFERENCE_PLANNING"
    PROPOSAL_REVISION_CONFIRMATION = "PROPOSAL_REVISION_CONFIRMATION"
    GREETING_CAPABILITIES = "GREETING_CAPABILITIES"
    POLICY_BLOCKED = "POLICY_BLOCKED"


class IngredientDemand(BaseModel):
    name: str
    normalizedConcept: Optional[str] = None
    quantityValue: Optional[float] = None
    quantityUnit: Optional[str] = None
    displayQuantity: str = "As needed"
    required: bool = True
    isPantryStaple: bool = False
    freshOnly: bool = False


class CatalogProductSummary(BaseModel):
    """Sanitized public/assistant-safe catalogue projection (never includes wholesale cost/margin)."""

    id: Optional[int] = None
    sku: Optional[str] = None
    name: str
    slug: Optional[str] = None
    categorySlug: Optional[str] = None
    categoryName: Optional[str] = None
    subcategory: Optional[str] = None
    brand: Optional[str] = None
    price: float
    unit: str = ""
    packageQty: Optional[float] = None
    packageUnit: Optional[str] = None
    stockQuantity: int = 0
    imageUrl: Optional[str] = None
    active: bool = True
    dietaryTags: List[str] = Field(default_factory=list)
    provenance: Optional[str] = None


class MatchedIngredientLine(BaseModel):
    ingredientName: str
    normalizedConcept: str
    recipeQuantity: str
    required: bool = True
    isPantryStaple: bool = False
    excludedByUser: bool = False
    matchStatus: Literal["MATCHED", "UNMATCHED", "OUT_OF_STOCK", "EXCLUDED_PANTRY"]
    matchReason: str = ""
    similarityScore: float = 0.0
    matchedProduct: Optional[CatalogProductSummary] = None
    selected: bool = False
    packQuantity: int = 0
    packDescription: str = ""
    unusedQuantity: Optional[str] = None
    pricePerPack: Optional[float] = None
    lineCost: float = 0.0
    inStock: bool = False
    alternatives: List[CatalogProductSummary] = Field(default_factory=list)
    substitutionApplied: bool = False
    substitutionReason: Optional[str] = None


class BudgetBreakdown(BaseModel):
    mode: Literal["strict", "flexible"] = "strict"
    budgetTarget: Optional[float] = None
    itemsSubtotal: float = 0.0
    deliveryFee: float = 0.0
    taxAmount: float = 0.0
    discountAmount: float = 0.0
    totalPayableEstimate: float = 0.0
    freeDeliveryThreshold: float = 500.0
    amountToFreeDelivery: float = 0.0
    status: Literal[
        "NO_BUDGET_SET",
        "WITHIN_BUDGET",
        "NEAR_BUDGET",
        "OVER_BUDGET",
        "INCOMPLETE_PLAN",
    ] = "NO_BUDGET_SET"
    budgetWarning: bool = False
    budgetDifference: float = 0.0
    optimizationApplied: bool = False
    optimizationNotes: List[str] = Field(default_factory=list)


class SmartAdditionItem(BaseModel):
    product: CatalogProductSummary
    rank: int
    bvsScore: float
    reason: str
    whyThis: str
    isAssociationRule: bool = True
    modeUsed: str = "enhanced_mba"
    components: Dict[str, Any] = Field(default_factory=dict)


class ProposalItem(BaseModel):
    productId: Optional[int] = None
    sku: Optional[str] = None
    name: str
    unit: str = ""
    imageUrl: Optional[str] = None
    price: float
    quantity: int = Field(ge=1, le=50)
    lineTotal: float
    source: Literal["REQUIRED_MEAL", "OPTIONAL_MEAL", "SMART_MBA", "DIRECT_PRODUCT"] = "REQUIRED_MEAL"
    inStock: bool = True
    stockQuantity: int = 0
    active: bool = True
    selected: bool = True


class ShoppingProposal(BaseModel):
    proposalId: str
    title: str
    dishNames: List[str] = Field(default_factory=list)
    servings: int = 3
    status: Literal["DRAFT", "VALIDATED", "CONFIRMED", "STALE"] = "DRAFT"
    items: List[ProposalItem] = Field(default_factory=list)
    budget: BudgetBreakdown = Field(default_factory=BudgetBreakdown)
    unmatchedCount: int = 0
    staleWarnings: List[str] = Field(default_factory=list)


class MealPlanSummary(BaseModel):
    dishName: str
    dishNames: List[str] = Field(default_factory=list)
    servings: int = 3
    budget: Optional[float] = None
    budgetMode: Literal["strict", "flexible"] = "strict"
    estimatedCost: float = 0.0
    deliveryFee: float = 0.0
    totalPayableEstimate: float = 0.0
    budgetWarning: bool = False
    budgetDifference: float = 0.0
    budgetBreakdown: BudgetBreakdown = Field(default_factory=BudgetBreakdown)
    ingredients: List[MatchedIngredientLine] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    unmatchedItems: List[str] = Field(default_factory=list)


class StructuredLlmPlan(BaseModel):
    """Schema returned by Gemini/Mock LLM before deterministic catalogue grounding."""

    intent: AssistantIntent = AssistantIntent.PRODUCT_SEARCH
    dishes: List[str] = Field(default_factory=list, max_length=6)
    servings: int = Field(default=3, ge=1, le=20)
    budget: Optional[float] = Field(default=None, ge=1.0, le=100000.0)
    budgetMode: Literal["strict", "flexible"] = "strict"
    dietaryPreferences: List[str] = Field(default_factory=list, max_length=5)
    excludeItems: List[str] = Field(default_factory=list, max_length=15)
    targetProductTerms: List[str] = Field(default_factory=list, max_length=10)
    ingredients: List[IngredientDemand] = Field(default_factory=list, max_length=35)
    pruneOptional: bool = False
    assistantSummary: str = ""


class ToolCallTrace(BaseModel):
    tool: str
    status: Literal["OK", "EMPTY", "DENIED", "ERROR"] = "OK"
    durationMs: float = 0.0
    itemCount: int = 0


class AssistantMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1200)
    sessionId: Optional[str] = Field(default=None, max_length=128)
    history: Optional[List[Dict[str, str]]] = None
    customerScope: Optional[str] = Field(default=None, max_length=128)
    customerId: Optional[str] = Field(default=None, max_length=128)
    cartSkus: List[str] = Field(default_factory=list, max_length=50)
    budget: Optional[float] = Field(default=None, ge=1.0, le=100000.0)
    budgetMode: Literal["strict", "flexible"] = "strict"
    dietaryPreferences: List[str] = Field(default_factory=list, max_length=5)
    servings: Optional[int] = Field(default=None, ge=1, le=20)
    providerMode: Optional[Literal["auto", "gemini", "mock", "offline"]] = None
    mockScenario: Optional[str] = Field(default=None, max_length=64)


class ProposalValidationRequest(BaseModel):
    proposalId: Optional[str] = None
    items: List[ProposalItem] = Field(default_factory=list, max_length=50)
    budget: Optional[float] = Field(default=None, ge=1.0, le=100000.0)
    budgetMode: Literal["strict", "flexible"] = "strict"


class AssistantResponse(BaseModel):
    sessionId: str
    reply: str
    intent: AssistantIntent
    providerMode: Literal["gemini", "mock", "offline"]
    providerModel: str
    isFallback: bool = False
    fallbackReason: Optional[str] = None
    latencyMs: float = 0.0
    safetyBlocked: bool = False
    toolCalls: List[ToolCallTrace] = Field(default_factory=list)
    products: List[CatalogProductSummary] = Field(default_factory=list)
    comparisonRows: List[Dict[str, Any]] = Field(default_factory=list)
    mealPlan: Optional[MealPlanSummary] = None
    proposal: Optional[ShoppingProposal] = None
    smartAdditions: List[SmartAdditionItem] = Field(default_factory=list)
    followUpPrompts: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
