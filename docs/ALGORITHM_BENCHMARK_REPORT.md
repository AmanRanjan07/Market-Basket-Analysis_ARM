# BasketIQ — Algorithm Benchmark Report (FP-Growth vs. ECLAT)

**Module:** `ai-service/mining/benchmark.py` (`run_benchmark_comparison`, `repetitions = 3`)  
**Environment:** Python `3.11.9`, Windows `AMD64`, `mlxtend==0.25.0`, `pandas==3.1.1`, `numpy==2.4.6`  

---

## 1. Benchmark Measurements (`3` Measured Repetitions per Algorithm)

| Dataset (`split=train`) | Algorithm | Encode Median (s) | Mine Median (s) | Rule Gen Median (s) | Total Median (s) | Std Dev (s) | Peak Python Heap (`tracemalloc`) | Itemsets / Rules |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `basketiq_synthetic` ($N=7,620$, $180$ SKUs, mean len `5.0651`) | **FP-Growth** (`mlxtend`) | `0.193380` | `1.742815` | `0.045903` | `1.983906` | `0.105692` | `9,445.92 KB` | `272` / `164` |
| `basketiq_synthetic` ($N=7,620$, $180$ SKUs, mean len `5.0651`) | **ECLAT** (Vertical TID) | `0.069331` | `0.157331` | `0.037009` | `0.261658` | `0.004113` | `4,351.77 KB` | `272` / `164` |
| `legacy_instacart` ($N=225$, $30$ items, mean len `6.8756`) | **FP-Growth** (`mlxtend`) | — | `0.310708` | — | `0.736119` | — | `2,640.22 KB` | `492` / `1,238` |
| `legacy_instacart` ($N=225$, $30$ items, mean len `6.8756`) | **ECLAT** (Vertical TID) | — | `0.017709` | — | `0.342220` | — | `2,346.69 KB` | `492` / `1,238` |

*Data loading duration (`basketiq_synthetic` JSON + metadata): `0.408161s`.*

---

## 2. Scientific Interpretation (Non-Universal Scoping)

- On these sparse-to-moderate supermarket training splits ($N = 7,620$, 180 SKUs, `max_itemset_length = 3`, `min_support = 0.01`), pure-Python **ECLAT** completed itemset mining faster (`0.157s` vs `1.743s` median) and used less traced heap (`4.35 MB` vs `9.45 MB`), primarily because vertical `frozenset` intersections only touch the sparse active transaction indices without sparse pandas DataFrame conversion overhead.
- This observation **does not establish universal algorithmic superiority**: on much larger transaction populations (millions of rows with high average support and deeper itemsets), vertical TID-sets grow linearly with $N$ whereas prefix-compressed FP-Trees share prefix paths efficiently.
