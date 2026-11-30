"""BasketIQ Phase 8 Grounded AI Shopping Assistant Engine."""

from .observability import metrics_recorder
from .schemas import (
    AssistantIntent,
    AssistantMessageRequest,
    AssistantResponse,
    CatalogProductSummary,
    MealPlanSummary,
    ProposalValidationRequest,
    ShoppingProposal,
)
from .service import BasketIQAssistantService

__all__ = [
    "AssistantIntent",
    "AssistantMessageRequest",
    "AssistantResponse",
    "BasketIQAssistantService",
    "CatalogProductSummary",
    "MealPlanSummary",
    "ProposalValidationRequest",
    "ShoppingProposal",
    "metrics_recorder",
]
