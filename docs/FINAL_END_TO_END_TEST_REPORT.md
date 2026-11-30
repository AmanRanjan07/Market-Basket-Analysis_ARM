# BasketIQ — Final End-to-End Test Report

| # | End-to-End Scenario | Execution Method | Observed Outcome | Status |
| :---: | :--- | :--- | :--- | :--- |
| 1 | Dataset upload → validation → cleaning → itemsets → rules → BVS → export | `pytest` (`test_phase14_2_research_lab.py`) + Browser E2E (`classroom_demo`) | `30 -> 27` rows, `15` itemsets, `15` rules, `BIQ-001` BVS `47.33/100`, 6 exports + SHA-256 manifest | **Verified** |
| 2 | Identical mining config → FP-Growth vs ECLAT parity | `pytest` (`test_phase4_mining.py`, `test_phase14_2_research_lab.py`) + Browser | 100% exact itemset & rule match (`15 vs 15` on demo; `272` itemsets / `164` rules on synthetic) | **Verified** |
| 3 | Selected recommendation → mathematical component inspection | `pytest` (`test_phase14_3_bvs_lab.py`) + Browser E2E (`BvsLaboratoryTab`) | `58.25/100` exact manual match; UCI `Profitability = UNAVAILABLE` renormalized cleanly | **Verified** |
| 4 | Same basket → different customer histories → personalized rankings | Live API + Browser E2E (`CartDrawer` + `BvsLaboratoryTab`) | `NO_HISTORY` (`52.65` Ghee) vs `ESTABLISHED_HISTORY` (`51.96` Sugar + 3 personalized picks) | **Verified** |
| 5 | Shopping basket → payment-free simulation → updated intelligence | `mvn test` (`DemoControllerTest`) + Browser E2E (`CartDrawer`) | `DEMO-TX-1F35545D` (`200`), `NO_HISTORY -> LIMITED_HISTORY (1 orders)`, `orders` & stock untouched | **Verified** |
| 6 | Operational model refresh → activation → consumption → rollback | `pytest` (`test_phase12_operational_lifecycle.py`) + `mvn test` | Atomic activation & rollback in `data/artifacts/operational/` without touching frozen Phase 9 | **Verified** |
| 7 | Frozen research artifact → dashboard → exact displayed metric | Browser E2E (`ResearchEvaluationTab`) + SHA-256 check | `HR@5 = 0.3027`, UCI `HR@5 = 0.0611`, `Est. Margin: UNAVAILABLE`, 5/5 SHA-256 match | **Verified** |
| 8 | Faculty presentation navigation (16 stages + guided jump + fullscreen) | Browser E2E (`1920×1080`, `1366×768`) | All 16 stages, stage `<select>`, Slide 11 jump to BVS Lab, and Fullscreen verified | **Verified** |
| 9 | Offline demonstration without internet access | `prepare_offline_demo.py` + `vite build` | `28/28` offline snapshots, `80/180` WebPs, `0` external CDN refs | **Verified** |
| 10 | Unauthorized access & invalid input rejection | `mvn test` (`AdminResearchLabControllerTest`, `DemoControllerTest`) + `pytest` | `403` on unauthenticated/non-admin Research Lab & Demo Simulate; `400` on empty/oversized CSV | **Verified** |
