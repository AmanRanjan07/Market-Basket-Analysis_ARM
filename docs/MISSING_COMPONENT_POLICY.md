# Missing Component & Graceful Degradation Policy

Implemented in [scoring.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/scoring.py).

## 1. Design Rule: Explicit `None`, Zero Substitution Forbidden
Optional missing features must **never** be filled with `0.0` (which unfairly depresses scores) or `1.0` / `0.5` (which invents evidence). Every component returns `{ "available": bool, "score": float | None, "reason": str }`.

## 2. Proportional Convex Renormalization
Whenever one or more optional components are unavailable (`R`, `P`, `S`, `N`, or `T`):
1. If mandatory `association_strength` (`A`) is unavailable (with `require_association_strength = True`), scoring stops cleanly (`valid = False`).
2. Otherwise `available_weight_sum` $= \sum_{k \in K_{\text{avail}}} w_k$ defines `evidence_coverage`.
3. Each active component weight scales proportionally: $\tilde{w}_k = w_k / W_{\text{avail}}$.
4. Inactive components report `contribution = None` and `effectiveWeight = 0.0`.

## 3. Real Degradation Scenarios Covered
| Scenario | Missing Components | Observed `evidence_coverage` (Balanced) | Behavior |
|---|---|---|---|
| Anonymous / Cold-Start Guest (`period` known) | `R` | `0.75` (`75%`) | Renormalizes `A, P, S, N, T` cleanly |
| Anonymous Guest, No Context (`contextKey=None`) | `R, T` | `0.65` (`65%`) | Pure basket + catalogue/rule signals |
| Legacy Dataset (`legacy_instacart`) | `R, P, S, T` | `0.40` (`40%`) | Uses `A` (0.75 eff) + `N` (0.25 eff); never fabricates cost/dates |
