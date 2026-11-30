# BasketIQ — ECLAT Algorithm Specification (`eclat.py`)

**Module:** `ai-service/mining/eclat.py` (`mine_frequent_itemsets_eclat`)  
**Vertical Index:** `ai-service/mining/encoding.py` (`build_vertical_tid_sets`)  

---

## 1. Independent Vertical TID-Set Design

Unlike FP-Growth (which compresses transactions into a horizontal prefix FP-Tree), ECLAT (**Equivalence Class Clustering and bottom-up Lattice Traversal**, Zaki 2000) operates independently on vertical transaction-ID sets (`frozenset[int]`):

1. **Vertical Index Construction:** Single pass over training baskets `0..N-1` constructs `{canonical_product_id: frozenset_of_tids}`.
2. **Singleton Pruning & Ordering:** Discard items with `len(tids) < effective_min_count`. Sort remaining singletons **ascending by support count** (breaking ties lexicographically) so sparse equivalence classes produce tiny intersections early in depth-first traversal.
3. **Equivalence-Class Projected DFS (`_expand`):**
   - For each frequent member `(item_j, tids_j)` in the current equivalence class:
     - Emit frequent itemset `prefix + (item_j,)` with exact cardinality `len(tids_j)` and `support = len(tids_j) / N`.
     - If `len(new_prefix) < max_itemset_length`, intersect `tids_j & tids_k` strictly for subsequent siblings `k > j` (zero duplicate candidates generated).
     - Retain only extensions where `len(inter_tids) >= effective_min_count` into `next_children` and recurse.
4. **Resource Safeguard (`max_candidates`):** Counts candidate intersections evaluated (`10,583` on `basketiq_synthetic` at `min_support = 0.01`) and flags `truncated = true` cleanly if `max_candidates` (`250,000` default) is ever reached rather than silently hanging or emitting incomplete artifacts.

---

## 2. Observed Execution Results (Training Splits Only)

| Dataset (`split=train`) | Training Baskets (`N`) | `min_support` | Frequent Itemsets | Candidates Evaluated | Truncated? | Exact Match vs FP-Growth |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `basketiq_synthetic` | `7,620` | `0.01` | **272** (`143`/`129`/`0`) | `10,583` | `false` | **100% Parity** |
| `legacy_instacart` | `225` | `0.05` | **492** (`26`/`128`/`338`) | Evaluated cleanly | `false` | **100% Parity** |
