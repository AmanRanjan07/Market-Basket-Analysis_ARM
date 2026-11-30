# Mathematical Formulation of BVS

Let $K = \{A, R, P, S, N, T\}$ denote the six scoring dimensions, $s_k \in [0, 1] \cup \{\text{None}\}$ the component score for candidate item $b$ under active rule $r = (X \to b)$, user $u$, and context $c$, and $w_k \ge 0$ the configured profile weights satisfying $\sum_{k \in K} w_k = 1$.

## 1. Effective Renormalized Weights
Define the available component indicator set:
$$K_{\text{avail}} = \{k \in K \mid s_k \text{ is finite and } \text{available}(k) = \text{True}\}$$

Preconditions:
- If `require_association_strength = True` and $A \notin K_{\text{avail}}$, BVS returns `valid = False, bvs = None`.
- Let `evidence_coverage` $= W_{\text{avail}} = \sum_{k \in K_{\text{avail}}} w_k$. If $W_{\text{avail}} \le 0$, scoring is invalid.

Effective weights are renormalized over observed dimensions:
$$\tilde{w}_k = \begin{cases} \dfrac{w_k}{W_{\text{avail}}}, & k \in K_{\text{avail}} \\ 0, & k \notin K_{\text{avail}} \end{cases}$$

Notice $\sum_{k \in K_{\text{avail}}} \tilde{w}_k = 1.0$.

## 2. Composite BVS Equation
$$\text{BVS}(r, u, c) = \sum_{k \in K_{\text{avail}}} \tilde{w}_k \cdot s_k \in [0, 1]$$
$$\text{BVS}_{100}(r, u, c) = \text{round}\!\left(100 \cdot \text{BVS}(r, u, c),\; 2\right)$$

## 3. Exact Verification Fixture (`section_28_bvs_exact`)
Verified in [validation.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/validation.py) and [test_phase6_enhanced_mba.py](file:///c:/Users/91799/Desktop/mba1/ai-service/tests/test_phase6_enhanced_mba.py):
- Balanced weights: $(w_A, w_R, w_P, w_S, w_N, w_T) = (0.30, 0.25, 0.15, 0.10, 0.10, 0.10)$.
- Component vector: $A = 0.85, R = 0.90, P = 0.65, S = 0.75, N = 0.50, T = 0.80$.
- Contributions: $0.255 + 0.225 + 0.0975 + 0.075 + 0.050 + 0.080 = \mathbf{0.7825}$ (`bvs100 = 78.25`).
- With $R$ omitted ($W_{\text{avail}} = 0.75$, $\tilde{w}_A = 0.30/0.75 = 0.40$): $\text{BVS} = 0.5575 / 0.75 \approx \mathbf{0.743333}$.
