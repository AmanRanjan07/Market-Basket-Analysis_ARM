# BasketIQ Phase 8 — Unit Conversion & Pack Sizing (`docs/UNIT_CONVERSION_AND_PACK_SIZING.md`)

**Module:** `ai-service/assistant_engine/units.py`

## 1. Exact `Decimal` Dimension Families
- **Mass (`MASS`):** `mg` (`0.001 g`), `g` (`1 g`), `kg` (`1000 g`).
- **Volume (`VOLUME`):** `ml` (`1 ml`), `tsp` (`5 ml`), `tbsp` (`15 ml`), `cup` (`240 ml`), `L` (`1000 ml`).
- **Count (`COUNT`):** `pcs` / `pc` / `piece` / `pieces` / `pack` / `eggs`.
- **Length (`LENGTH`):** `m`.

## 2. Explicit Cross-Family Guard
`convert_quantity()` raises `IncompatibleUnitError` whenever source and target belong to distinct dimensions (e.g., `250 g` requested vs `1 L` liquid oil bottle) without silent density guesses. Liquid cooking ingredients (oil, milk, ghee, cream) specify volume dimensions natively (`ml`/`L`).

## 3. Pre-Ceiling Aggregation & Pack Calculation
- Multi-meal demands sharing a canonical concept and unit family (`300 g` + `400 g` tomatoes = `700 g`) are summed in `matching.aggregate_demands()` **before** dividing by store package sizes.
- `compute_pack_plan()` calculates $\lceil \text{required}_{\text{base}} / \text{pack}_{\text{base}} \rceil$ using `Decimal` arithmetic:
  - Example A: `750 g` against `1 kg` rice pack -> `1 pack`, `unusedQuantity = "250 g"`.
  - Example B: `1.2 L` against `1 L` cooking oil -> `2 packs`, `unusedQuantity = "800 ml"`.
  - Example C: `700 g` aggregated tomatoes against `1 kg` -> `1 pack`, `unusedQuantity = "300 g"`.
- Selected pack quantities are capped cleanly by live `stockQuantity`.
