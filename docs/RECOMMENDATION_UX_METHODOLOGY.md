# Recommendation UX & Explainability Methodology (Phase 7)

Implemented via [RecommendationExplainPopover.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/RecommendationExplainPopover.jsx), [ProductCard.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/ProductCard.jsx), [HomePage.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/pages/HomePage.jsx), [ProductDetailPage.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/pages/ProductDetailPage.jsx), and [CartDrawer.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/CartDrawer.jsx).

## 1. Progressive Disclosure Pattern (`Why this?`)
Instead of cluttering clean retail product thumbnails with metric badges or verbose dataset walls:
- Product imagery remains completely unobstructed inside `ProductCard`.
- Shoppers see crisp, evidence-backed pills (`"Recommended based on your current basket"`, `"Consistent historical association"`, or `"Same category"`).
- Clicking `"Why this?"` expands an accessible collapsible card displaying the human-readable rule evidence, exact numerical rule support/confidence/lift (strictly omitted on fallback cards where `metricsAvailable === false`), and an educational note clarifying that lift measures statistical co-occurrence rather than causal proof.

## 2. Safeguards Preserved in UI
- **Cold-Start Honesty:** `"Recommended for You"` on `HomePage` renders **only** when authenticated `/api/recommendations/personalized` confirms `personalizedHistoryUsed === true`; anonymous guests see `"Discover Smart Pairings"` explicitly framed around simulated BasketIQ training transactions.
- **Zero Profitability Leakage:** Unit wholesale cost, `costPriceSource`, and estimated gross margins remain strictly invisible on every shopper UI surface.
- **Graceful Degradation (Journey D Verified):** Stopping FastAPI (`:8000`) cleanly falls back on `/products/1` to `"Discover Related Products"` (same-category `Staples & Essentials` cards with `"Same category"` and zero fabricated lift/support metrics) while leaving cart and catalogue unaffected.
