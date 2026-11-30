# Explainable Recommendation Methodology

Implemented in [explanations.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/explanations.py).

## 1. Deterministic Evidence Rules (Zero LLM Hallucination)
Every recommendation explanation (headline sentence + reason tags) is constructed deterministically from verified numeric components rather than LLM-generated text. Rules prevent contradictory claims:
- Customer history tags (`"Matches your previous purchases"`, `"Matches a category you have purchased previously"`, `"Popular among similar shopping profiles"`) emit **only** when `customer_relevance.available == True` and the corresponding condition holds.
- Cold-start shoppers receive `"Recommended based on your current basket"` alongside verified support/confidence/lift provenance.
- Temporal context tags (`"Relevant to morning/evening shopping"`) emit only when `product_affinity_ratio >= 1.25` with `evidence_sufficient == True`.
- Stability tag (`"Consistent historical association"`) emits only when `stability.available == True` and `S >= 0.65`.

## 2. Two-Tier Audience Isolation
| Audience | Allowed Fields | Strictly Redacted Fields |
|---|---|---|
| Public / Shopper (`ProductDetailPage`, `CartDrawer`, `/api/recommendations/*`) | `reason`, `explanationTags`, `support`, `confidence`, `lift`, `mode`, `historyTier`, sanitized `ProductDto` | `costPrice`, `costPriceSource`, `estimatedUnitGrossProfit`, `estimatedGrossMarginPct`, `profitabilityDetails`, `adminBreakdown` |
| Administrative (`AdminBVSInspector`, `/api/admin/enhanced-mba/*`) | Full `adminBreakdown`: `componentScores`, `effectiveWeights`, `componentContributions`, `bvs100`, `evidenceCoverage`, `renormalized`, `profitabilityDetails`, `traditionalRank` vs `enhancedRank` | N/A (`ROLE_ADMIN` required) |
