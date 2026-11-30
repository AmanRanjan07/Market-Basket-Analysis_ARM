# BasketIQ — Association-Rule Mathematics & Hand-Calculated Validation

**Modules:** `ai-service/mining/metrics.py` (`compute_rule_metrics`), `ai-service/mining/association_rules.py`, `ai-service/mining/validation.py`  

---

## 1. Exact Mathematical Formulations

Let $N$ be total eligible training transactions (including single-item baskets), $\text{count}(A)$ transactions containing all items in $A$, $\text{count}(B)$ transactions containing $B$, and $\text{count}(A \cup B)$ transactions containing both ($A \neq \emptyset, B \neq \emptyset, A \cap B = \emptyset$):

1. **Support:**
   $$\text{support}(A \rightarrow B) = \frac{\text{count}(A \cup B)}{N}$$
2. **Confidence** *(directional conditional probability)*:
   $$\text{confidence}(A \rightarrow B) = \frac{\text{count}(A \cup B)}{\text{count}(A)} \quad (\neq \text{confidence}(B \rightarrow A) \text{ in general})$$
3. **Lift:**
   $$\text{lift}(A \rightarrow B) = \frac{\text{confidence}(A \rightarrow B)}{\text{support}(B)} = \frac{\text{support}(A \cup B)}{\text{support}(A) \cdot \text{support}(B)}$$
   - $\text{lift} > 1$: Positive co-occurrence association (never implies causation).
   - $\text{lift} = 1$: Statistical independence.
   - $\text{lift} < 1$: Negative co-occurrence association.
4. **Leverage:**
   $$\text{leverage}(A \rightarrow B) = \text{support}(A \cup B) - \text{support}(A) \cdot \text{support}(B)$$
5. **Conviction:**
   $$\text{conviction}(A \rightarrow B) = \frac{1 - \text{support}(B)}{1 - \text{confidence}(A \rightarrow B)}$$
   - When $\text{confidence}(A \rightarrow B) = 1.0$, denominator $(1 - 1) = 0$; BasketIQ stores `conviction: null` and `conviction_is_infinite: true` and uses `json.dumps(..., allow_nan=False)` so `Infinity`/`NaN` never corrupts JSON.

---

## 2. Hand-Calculated 5-Transaction Fixture Validation (`validate_hand_calculated_fixtures`)

Transactions: `T1={Bread,Butter,Milk}`, `T2={Bread,Butter}`, `T3={Bread,Milk}`, `T4={Butter,Milk}`, `T5={Bread,Butter,Milk}` ($N = 5$):

- Observed Counts Verified by Both FP-Growth & ECLAT: `Bread=4`, `Butter=4`, `Milk=4`, `{Bread,Butter}=3`, `{Bread,Milk}=3`, `{Butter,Milk}=3`, `{Bread,Butter,Milk}=2` (`7` itemsets total).
- Verified Rule `Bread -> Butter`:
  - `support = 3/5 = 0.60`
  - `confidence = 3/4 = 0.75`
  - `lift = 0.75 / 0.80 = 0.9375`
  - `leverage = 0.60 - (0.80 * 0.80) = -0.04`
  - `conviction = (1 - 0.80) / (1 - 0.75) = 0.80`

Additional unit fixtures in `ai-service/tests/test_phase4_mining.py` verify strong positive rules, independent rules (`lift = 1.0, leverage = 0.0`), negative rules (`lift < 1.0, leverage < 0.0`), perfect confidence (`conviction_is_infinite = True`), zero-denominator `ValueError`, empty/single-item baskets, and multi-item antecedents (`max_itemset_length = 3`).
