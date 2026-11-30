# BasketIQ — Cold-Start Handling Strategy (`relevance.py` + `CustomerIntelligenceController.java`)

**Implementations:** `ai-service/intelligence/relevance.py` (`resolve_cold_start_profile`), `CustomerIntelligenceController.java` (`/api/intelligence/me`)

---

## 1. Evidence-Based History Tiers

| Tier (`history_tier`) | Trigger Condition (Completed Non-Cancelled Orders) | Fallback Signal Used | Explanation Emitted |
| --- | --- | --- | --- |
| **`NO_HISTORY`** | `total_orders == 0` | Current basket Phase 4 association rules & global training popularity | `"Based on products in your current basket."` |
| **`LIMITED_HISTORY`** | `1 <= total_orders <= 4` | Blended limited product/category affinity + Phase 4 rules | `"Based on products in your current basket alongside <N> completed order(s)."` |
| **`ESTABLISHED_HISTORY`** | `total_orders >= 5` | Established affinity + segment preference + association rules | `"Informed by <N> prior completed orders and category affinity patterns."` |

---

## 2. Privacy & Isolation Guarantees

- Authenticated users (`app_user:<id>`) are strictly resolved via JWT `@AuthenticationPrincipal UserPrincipal.getId()`.
- New registered users start cleanly at `NO_HISTORY` (`0` eligible orders) and are **never** linked to synthetic customers (`basketiq_synthetic:*`) or legacy CSV IDs (`instacart_legacy:*`).
- Zero statements like `"Recommended from your previous purchases"` are generated when `personalized_evidence_available == false`.
