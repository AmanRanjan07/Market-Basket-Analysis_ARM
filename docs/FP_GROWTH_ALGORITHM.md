# BasketIQ — FP-Growth Algorithm Specification (`fp_growth.py`)

**Module:** `ai-service/mining/fp_growth.py` (`mine_frequent_itemsets_fpgrowth`)  
**Encoding Module:** `ai-service/mining/encoding.py` (`encode_for_fp_growth`)  
**Library:** `mlxtend==0.25.0` (`mlxtend.frequent_patterns.fpgrowth`, `TransactionEncoder(sparse=True)`) verified compatible with `pandas==3.1.1`, `numpy==2.4.6`, `scipy==1.17.1`  

---

## 1. Algorithmic Mechanics

1. **Frequency Count & Pruning:** Compute singleton transaction counts `count(item)` over `N` eligible training baskets (retaining single-item baskets in denominator `N`) and prune items below `effective_min_count = ceil(min_support * N - 1e-12)`.
2. **Sparse Horizontal Encoding:** Encode frequent columns into a memory-efficient sparse boolean DataFrame (`scipy.sparse` via `pd.DataFrame.sparse.from_spmatrix`) avoiding dense matrix allocation.
3. **FP-Tree & Conditional Pattern Bases:** `mlxtend.frequent_patterns.fpgrowth` builds the compressed FP-Tree ordered by descending item frequency with header-table node links, recursively extracts conditional pattern bases for each suffix item, builds conditional FP-Trees, and enumerates frequent itemsets up to `max_itemset_length`.
4. **Exact Integer Reconciliation:** For every candidate frequent itemset returned by `mlxtend`, `mine_frequent_itemsets_fpgrowth` computes exact integer support count `len(TID_i1 & TID_i2 & ...)` directly from vertical TID-sets and filters `exact_count >= min_count`, eliminating floating-point rounding drift (`support = exact_count / N`).

---

## 2. Observed Execution Results (Training Splits Only)

| Dataset (`split=train`) | Training Baskets (`N`) | Held-Out Test Excluded | `min_support` (`min_count`) | Frequent Itemsets Total | By Length (`1 / 2 / 3`) |
| --- | ---: | ---: | ---: | ---: | --- |
| `basketiq_synthetic` (180 SKUs) | `7,620` | `1,905` | `0.01` (`77`) | **272** | `143` / `129` / `0` |
| `legacy_instacart` (30 products) | `225` | `75` | `0.05` (`12`) | **492** | `26` / `128` / `338` |
| Edge Cases (`empty`, `all singletons`) | `0` / `4` | `0` | `0.20` / `0.50` | `0` / `2` | Handled cleanly without errors |
