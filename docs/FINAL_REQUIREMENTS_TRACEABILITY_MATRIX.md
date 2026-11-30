# BasketIQ — Final Requirements Traceability Matrix (O1–O5 & REQ-F01–REQ-F12)

| ID | Requirement / Objective | Verification Evidence | Classification |
| :--- | :--- | :--- | :--- |
| **O1** | Transaction preprocessing & chronological zero-leakage split | `pipeline/preprocessing.py`, SHA-256 pre-test leakage audit (`0` overlapping orders), `test_phase14_2_research_lab.py` | **Verified** |
| **O2** | Dual-algorithm frequent itemset & rule mining (FP-Growth + ECLAT) | `fp_growth.py` & `eclat.py` 100% parity; ECLAT ~11x speedup; interactive Stage D mining | **Verified** |
| **O3** | Customer RFM/K-Means segmentation & temporal intelligence | `rfm.py`, `clustering.py`, `temporal.py`, live `DemoService` + `CartDrawer` profile comparison | **Verified** |
| **O4** | Composite 6-Signal Business Value Score (BVS) & held-out evaluation | `enhanced_mba/`, `BvsLaboratoryTab.jsx`, `test_phase14_3_bvs_lab.py`, Cluster Bootstrap (`B=2000`) | **Verified** |
| **O5** | Full-stack retail intelligence & faculty demonstration platform | React + Spring Boot + FastAPI stack, 15-slide Presentation Mode, 28 offline snapshots | **Verified** |
| **REQ-F01** | Product catalogue, categories & search (80 storefront / 180 research) | `StrategyBStorefrontCurationTest`, 24/24 catalogue `.webp` & 30/30 homepage `.webp` verified | **Verified** |
| **REQ-F02** | Dataset selection & bounded CSV upload with explicit mapping | `research_lab.py` (`5 MB` / `50k` rows), `AdminResearchLabController.java`, `ResearchLabTab.jsx` | **Verified** |
| **REQ-F03** | Data quality diagnostics (missing, duplicates, cancelled, invalid, overlaps) | `research_lab.py` Stage B (`30 -> 27` rows on `classroom_demo`), `test_phase14_2_research_lab.py` | **Verified** |
| **REQ-F04** | Exploratory Data Analysis (top items, basket sizes, availability flags) | `research_lab.py` Stage C + `OverviewTab.jsx` | **Verified** |
| **REQ-F05** | Configurable FP-Growth & ECLAT mining + parity comparison | `AssociationMiningTab.jsx` + `ResearchLabTab.jsx` Stage D | **Verified** |
| **REQ-F06** | Customer segmentation & live purchase history personalization | `CustomerIntelligenceTab.jsx`, `DemoService.java`, `RecommendationController.java` | **Verified** |
| **REQ-F07** | Temporal purchasing patterns & context-aware lift | `TemporalIntelligenceTab.jsx`, `BvsLaboratoryTab.jsx` (`MORNING` vs `EVENING`) | **Verified** |
| **REQ-F08** | Transparent 6-component BVS scoring & weight experimentation | `BvsLaboratoryTab.jsx` Mathematical Audit Table + `test_phase14_3_bvs_lab.py` | **Verified** |
| **REQ-F09** | Explainable recommendations & supporting rule counts | `RecommendationExplainPopover.jsx`, `BvsLaboratoryTab.jsx` Rule Inspector | **Verified** |
| **REQ-F10** | Payment-free demo basket & isolated simulation pathway | `DemoController.java`, `CartDrawer.jsx`, `DemoControllerTest.java` | **Verified** |
| **REQ-F11** | Operational model lifecycle (isolated refresh & rollback) | `operational_lifecycle.py`, `AdminController.java`, `AdminDashboardPage.jsx` | **Verified** |
| **REQ-F12** | RBAC security, zero credential leakage & offline projector readiness | `SecurityConfig.java`, `AdminResearchLabControllerTest.java`, credential scan (`0` hits), 28 offline snapshots | **Verified** |
