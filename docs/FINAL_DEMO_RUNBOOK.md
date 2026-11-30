# BasketIQ — Final Faculty Demonstration Runbook

## 1. Local Startup & Credentials (Zero Internet Required)

From `c:\Users\91799\Desktop\mba1`:
```powershell
.\scripts\start_basketiq_local.ps1
```
- **Storefront:** `http://localhost:5173/`
- **Admin & Research Workbench:** `http://localhost:5173/admin`
- **Demonstration Account:** Configured locally via `BASKETIQ_TEST_ADMIN_EMAIL` (`admin.test@basketiq.local`) and `BASKETIQ_TEST_ADMIN_PASSWORD` in `start_basketiq_local.ps1` (do not hardcode passwords in slides).
- **Stop Stack:** `.\scripts\stop_basketiq_local.ps1`

---

## 2. Full Demonstration Sequence (~15 Minutes)
1. **Stage 1–3 (`Presentation Mode`):** Open `/admin` → `Presentation Mode`, review problem statement, 3-tier architecture, and tri-dataset provenance.
2. **Stage 4–6 (`Open Interactive MBA Lab`):** Select `classroom_demo` (`30` rows), run Stage B cleaning (`30 -> 27` rows), Stage C EDA, and Stage D FP-Growth vs ECLAT (`15` itemsets, `15` rules, `EXACT MATCH`).
3. **Stage 7–11 (`Association Mining Lab` & `BVS Simulator Lab`):** Inspect Support–Confidence–Lift scatter + Cross-Selling pairings (`6.42x`), then open `BVS Simulator Lab` (`BIQ-001,BIQ-018` → `#1 Pure Bilona Desi Cow Ghee`, `BVS 58.25/100`), switch to `uci_online_retail_ii` (`Est. Margin (P) = UNAVAILABLE`).
4. **Stage 12–13 (`Open Live Storefront`):** Add `Premium Aged Basmati Rice (1 kg)` to basket, open `Your Shopping Basket`, toggle `Analyst Mode`, compare `New Customer (Cold-Start)` (`52.65` Ghee) vs `Returning Customer (Established)` (`51.96` Sugar), and click `Complete Demo Basket (No Payment)` (`DEMO-TX-...`, `LIMITED_HISTORY (1 orders)`).
5. **Stage 14–16 (`Research Evaluation` & `Stage 16`):** Review Cluster Bootstrap CIs, Pareto Frontier, UCI negative/boundary finding, and O1–O5 conclusions.

## 3. Standard Demonstration Sequence (~8–10 Minutes)
- Focus on: `Presentation Mode` (Stages 1, 10, 15, 16) → `Interactive MBA Lab` (`classroom_demo` Stage B + Stage D parity) → `BVS Simulator Lab` (`BIQ-001,BIQ-018` + `Personalization Comparison`) → `Research Evaluation` (Dataset C vs UCI).

## 4. Emergency Offline Demonstration (~3–5 Minutes)
- If local backend/AI services encounter an issue, the frontend automatically serves the **28/28 verified offline snapshots** (`frontend/public/offline_demo/`) with explicit `Offline Verified Snapshot` provenance labels, `80/180` local WebPs, and `Presentation Mode` Stages 1–16 without internet connectivity.
