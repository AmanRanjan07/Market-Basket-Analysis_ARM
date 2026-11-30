"""
Fast Hash-Indexed Association-Rule Store for O(1) and Inverted-Index Rule Lookups.
Supports antecedent, consequent, exact antecedent set, basket subset, and top-K queries.
"""

from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Set, Tuple


class RuleIndex:
    """In-memory inverted index over validated Phase 4 association rules."""

    def __init__(self, metadata: Dict[str, Any], itemsets: List[Dict[str, Any]], rules: List[Dict[str, Any]]):
        self.metadata = metadata
        self.itemsets = itemsets
        self.rules = list(rules)
        self.by_rule_id: Dict[str, Dict[str, Any]] = {}
        self.by_antecedent_item: Dict[str, List[Dict[str, Any]]] = {}
        self.by_consequent_item: Dict[str, List[Dict[str, Any]]] = {}
        self.by_exact_antecedent: Dict[Tuple[str, ...], List[Dict[str, Any]]] = {}

        for r in self.rules:
            rid = r.get("rule_id")
            if rid:
                self.by_rule_id[rid] = r
            ant = tuple(sorted(r.get("antecedent", [])))
            cons = tuple(sorted(r.get("consequent", [])))
            self.by_exact_antecedent.setdefault(ant, []).append(r)
            for item in ant:
                self.by_antecedent_item.setdefault(item, []).append(r)
            for item in cons:
                self.by_consequent_item.setdefault(item, []).append(r)

    def get_rule(self, rule_id: str) -> Optional[Dict[str, Any]]:
        return self.by_rule_id.get(rule_id)

    def rules_for_antecedent_item(self, canonical_product_id: str) -> List[Dict[str, Any]]:
        return list(self.by_antecedent_item.get(canonical_product_id, []))

    def rules_for_consequent_item(self, canonical_product_id: str) -> List[Dict[str, Any]]:
        return list(self.by_consequent_item.get(canonical_product_id, []))

    def rules_for_exact_antecedent(self, antecedent_items: Iterable[str]) -> List[Dict[str, Any]]:
        key = tuple(sorted({str(x).strip() for x in antecedent_items if x}))
        return list(self.by_exact_antecedent.get(key, []))

    def rules_involving_product(self, canonical_product_id: str) -> List[Dict[str, Any]]:
        seen: Set[str] = set()
        out: List[Dict[str, Any]] = []
        for r in self.by_antecedent_item.get(canonical_product_id, []) + self.by_consequent_item.get(canonical_product_id, []):
            rid = r["rule_id"]
            if rid not in seen:
                seen.add(rid)
                out.append(r)
        return self._sort_rules(out, sort_by="confidence", descending=True)

    def match_basket(self, basket_product_ids: Iterable[str]) -> List[Dict[str, Any]]:
        """
        Return all rules whose antecedent A is a non-empty subset of basket_set
        and whose consequent contains at least one item NOT already in basket_set.
        Uses the inverted antecedent index to avoid scanning unrelated rules.
        """
        basket_set: FrozenSet[str] = frozenset(str(x).strip() for x in basket_product_ids if x and str(x).strip())
        if not basket_set:
            return []

        candidate_ids: Set[str] = set()
        candidates: List[Dict[str, Any]] = []
        for item in basket_set:
            for r in self.by_antecedent_item.get(item, []):
                rid = r["rule_id"]
                if rid not in candidate_ids:
                    candidate_ids.add(rid)
                    candidates.append(r)

        matched: List[Dict[str, Any]] = []
        for r in candidates:
            ant_set = frozenset(r["antecedent"])
            cons_set = frozenset(r["consequent"])
            if ant_set.issubset(basket_set) and not cons_set.issubset(basket_set):
                matched.append(r)

        return self._sort_rules(matched, sort_by="confidence", descending=True)

    def query_rules(
        self,
        sort_by: str = "confidence",
        descending: bool = True,
        search: Optional[str] = None,
        product_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        pool = self.rules_involving_product(product_id) if product_id else list(self.rules)
        if search:
            q = search.strip().lower()
            pool = [
                r for r in pool
                if any(q in name.lower() for name in r.get("antecedent_names", []))
                or any(q in name.lower() for name in r.get("consequent_names", []))
                or any(q in cid.lower() for cid in r.get("antecedent", []))
                or any(q in cid.lower() for cid in r.get("consequent", []))
                or q in r.get("rule_id", "").lower()
            ]
        ordered = self._sort_rules(pool, sort_by=sort_by, descending=descending)
        total = len(ordered)
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        return {
            "items": ordered[start:end],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size) if total else 1,
        }

    def query_itemsets(
        self,
        length: Optional[int] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Dict[str, Any]:
        pool = list(self.itemsets)
        if length is not None:
            pool = [it for it in pool if it.get("length") == length]
        if search:
            q = search.strip().lower()
            pool = [it for it in pool if any(q in item.lower() for item in it.get("items", []))]
        total = len(pool)
        start = max(0, (page - 1) * page_size)
        end = start + page_size
        return {
            "items": pool[start:end],
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": max(1, (total + page_size - 1) // page_size) if total else 1,
        }

    @staticmethod
    def _sort_rules(rules: List[Dict[str, Any]], sort_by: str = "confidence", descending: bool = True) -> List[Dict[str, Any]]:
        valid_fields = {"confidence", "lift", "support", "leverage"}
        primary = sort_by if sort_by in valid_fields else "confidence"
        sign = -1.0 if descending else 1.0

        def _key(r: Dict[str, Any]):
            val = float(r[primary]) if r.get(primary) is not None else -1.0
            conf = float(r["confidence"]) if r.get("confidence") is not None else -1.0
            lift = float(r["lift"]) if r.get("lift") is not None else -1.0
            supp = float(r["support"]) if r.get("support") is not None else -1.0
            return (sign * val, -conf, -lift, -supp, r.get("rule_id", ""))

        return sorted(rules, key=_key)
