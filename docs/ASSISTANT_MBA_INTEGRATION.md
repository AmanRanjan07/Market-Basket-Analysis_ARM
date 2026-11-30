# BasketIQ Phase 8 — Enhanced MBA Integration (`docs/ASSISTANT_MBA_INTEGRATION.md`)

**Modules:** `ai-service/assistant_engine/mba_bridge.py`, `frontend/src/components/assistant/AssistantSmartAdditions.jsx`

1. **Direct Phase 6 Coupling:** `get_smart_basket_additions()` calls `enhanced_mba_service.recommend()` across `dataset_id="basketiq_synthetic"` with live IST period (`period:MORNING`/`AFTERNOON`/`EVENING`/`NIGHT`), active in-stock SKU filter (`active_skus`), and server-derived `customer_id`.
2. **Cost & Admin Data Isolation:** Always enforces `include_admin_breakdown=False` and filters `components` strictly to customer-safe metrics (`associationStrength`, `customerRelevance`, `temporalRelevance`, `stability`, `novelty`), **never** surfacing profitability margins or `costPrice`.
3. **Strict UI & Cart Separation:** Ranked suggestions appear inside a dedicated `"Optional Smart Basket Additions"` panel with interactive `"Why this?"` disclosures citing BVS and association provenance—never disguised as required recipe ingredients or auto-added to cart.
4. **No Cross-Purpose Confusion:** Association rules never act as ingredient substitutions (`substitutions.py` strictly governs replacements).
