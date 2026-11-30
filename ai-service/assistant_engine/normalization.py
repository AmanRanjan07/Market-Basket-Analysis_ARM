"""Indian supermarket grocery normalization, synonym expansion, and non-equivalence guards."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class ConceptRule:
    canonical: str
    synonyms: Tuple[str, ...]
    search_tokens: Tuple[str, ...]
    allowed_categories: Tuple[str, ...] = ()
    allowed_subcategories: Tuple[str, ...] = ()
    blocked_subcategories: Tuple[str, ...] = ()
    blocked_terms: Tuple[str, ...] = ()
    requires_non_food: bool = False
    default_pantry_staple: bool = False
    fresh_produce_only: bool = False


CONCEPT_RULES: Dict[str, ConceptRule] = {
    "salt": ConceptRule(
        canonical="salt",
        synonyms=("salt", "namak", "iodized salt", "rock salt", "sendha namak", "table salt", "pink salt"),
        search_tokens=("iodized salt", "pink rock salt", "salt"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Salts",),
        blocked_subcategories=("Butter", "Chips", "Biscuits", "Cookies", "Namkeen", "Popcorn", "Crackers", "Nuts & Seeds", "Healthy Snacks"),
        blocked_terms=("butter", "chips", "crackers", "popcorn", "peanuts", "makhana", "moong dal snack", "biscuits"),
        default_pantry_staple=True,
    ),
    "cooking_oil": ConceptRule(
        canonical="cooking_oil",
        synonyms=("cooking oil", "vegetable oil", "sunflower oil", "groundnut oil", "mustard oil", "rice bran oil", "olive oil", "tel", "oil"),
        search_tokens=("cooking oil", "sunflower", "groundnut", "mustard oil", "rice bran", "olive oil"),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Oils",),
        blocked_subcategories=("Hair Care", "Bath & Body", "Chips", "Crackers"),
        blocked_terms=("hair oil", "coconut hair", "shampoo", "soap", "banana chips", "olive oil crackers", "crackers"),
        default_pantry_staple=True,
    ),
    "hair_oil": ConceptRule(
        canonical="hair_oil",
        synonyms=("hair oil", "coconut hair oil", "scalp oil"),
        search_tokens=("hair oil", "coconut hair oil"),
        allowed_categories=("personal-care",),
        allowed_subcategories=("Hair Care",),
        requires_non_food=True,
    ),
    "ghee": ConceptRule(
        canonical="ghee",
        synonyms=("ghee", "desi ghee", "cow ghee", "bilona ghee", "clarified butter"),
        search_tokens=("ghee", "bilona"),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Ghee",),
    ),
    "butter": ConceptRule(
        canonical="butter",
        synonyms=("butter", "makhan", "salted butter", "unsalted butter", "cooking butter", "table butter"),
        search_tokens=("table butter", "salted butter", "cooking butter"),
        allowed_categories=("dairy-breakfast",),
        allowed_subcategories=("Butter",),
        blocked_subcategories=("Spreads", "Cookies", "Popcorn", "Biscuits"),
        blocked_terms=("peanut butter", "cashew butter", "cookies", "popcorn"),
    ),
    "peanut_butter": ConceptRule(
        canonical="peanut_butter",
        synonyms=("peanut butter", "unsweetened peanut butter", "crunchy peanut butter"),
        search_tokens=("peanut butter",),
        allowed_categories=("bakery-cereals",),
        allowed_subcategories=("Spreads",),
    ),
    "milk": ConceptRule(
        canonical="milk",
        synonyms=("milk", "doodh", "toned milk", "full cream milk", "fresh milk", "plain milk"),
        search_tokens=("toned fresh milk", "full cream gold milk", "toned milk"),
        allowed_categories=("dairy-breakfast",),
        allowed_subcategories=("Milk",),
        blocked_subcategories=("Dairy Drinks", "Dairy Staples", "Chocolates"),
        blocked_terms=("chocolate", "flavoured", "kesar badam", "milk powder", "skimmed milk powder"),
    ),
    "paneer": ConceptRule(
        canonical="paneer",
        synonyms=("paneer", "malai paneer", "cottage cheese", "low fat paneer"),
        search_tokens=("paneer",),
        allowed_categories=("dairy-breakfast",),
        allowed_subcategories=("Paneer",),
        blocked_subcategories=("Gravies", "Ready Meals"),
        blocked_terms=("ready cooking gravy", "makhani ready"),
    ),
    "curd": ConceptRule(
        canonical="curd",
        synonyms=("curd", "dahi", "yogurt", "greek yogurt", "set curd"),
        search_tokens=("curd", "dahi", "yogurt"),
        allowed_categories=("dairy-breakfast",),
        allowed_subcategories=("Curd & Yogurt",),
        blocked_terms=("mango fruit yogurt",),
    ),
    "cream": ConceptRule(
        canonical="cream",
        synonyms=("cream", "fresh cream", "cooking cream", "malai cream"),
        search_tokens=("cooking cream", "cream"),
        allowed_categories=("dairy-breakfast",),
        allowed_subcategories=("Cream",),
        blocked_terms=("biscuits", "chocolate cream"),
    ),
    "eggs": ConceptRule(
        canonical="eggs",
        synonyms=("egg", "eggs", "anda", "brown eggs"),
        search_tokens=("eggs", "brown eggs"),
        allowed_categories=("dairy-breakfast",),
        allowed_subcategories=("Eggs",),
    ),
    "rice": ConceptRule(
        canonical="rice",
        synonyms=("rice", "chawal", "basmati", "basmati rice", "sona masoori", "brown basmati"),
        search_tokens=("basmati rice", "sona masoori rice", "rice"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Rice",),
        blocked_subcategories=("Breakfast Grains", "Oils"),
        blocked_terms=("poha", "flattened rice", "rice bran oil"),
    ),
    "atta": ConceptRule(
        canonical="atta",
        synonyms=("atta", "whole wheat flour", "wheat flour", "chakki atta", "gehu atta", "multigrain atta"),
        search_tokens=("chakki atta", "atta"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Flours",),
        blocked_subcategories=("Noodles",),
        blocked_terms=("noodles",),
    ),
    "maida": ConceptRule(
        canonical="maida",
        synonyms=("maida", "all-purpose flour", "all purpose flour", "refined flour"),
        search_tokens=("maida",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Flours",),
    ),
    "besan": ConceptRule(
        canonical="besan",
        synonyms=("besan", "gram flour", "chana besan"),
        search_tokens=("besan",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Flours",),
    ),
    "toor_dal": ConceptRule(
        canonical="toor_dal",
        synonyms=("toor dal", "arhar dal", "arhar", "tuvar dal", "dal"),
        search_tokens=("toor dal", "arhar"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Pulses & Dals",),
        blocked_terms=("makhani pouch", "moong dal snack"),
    ),
    "moong_dal": ConceptRule(
        canonical="moong_dal",
        synonyms=("moong dal", "yellow moong dal", "split moong"),
        search_tokens=("moong dal",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Pulses & Dals",),
        blocked_subcategories=("Namkeen",),
        blocked_terms=("snack",),
    ),
    "chana_dal": ConceptRule(
        canonical="chana_dal",
        synonyms=("chana dal", "bengal gram dal"),
        search_tokens=("chana dal",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Pulses & Dals",),
    ),
    "masoor_dal": ConceptRule(
        canonical="masoor_dal",
        synonyms=("masoor dal", "red masoor"),
        search_tokens=("masoor dal",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Pulses & Dals",),
    ),
    "rajma": ConceptRule(
        canonical="rajma",
        synonyms=("rajma", "red kidney beans", "kashmiri rajma"),
        search_tokens=("rajma",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Pulses & Dals",),
    ),
    "kabuli_chana": ConceptRule(
        canonical="kabuli_chana",
        synonyms=("chole", "kabuli chana", "chickpeas", "white chickpeas"),
        search_tokens=("kabuli chana", "chickpeas"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Pulses & Dals",),
    ),
    "sugar": ConceptRule(
        canonical="sugar",
        synonyms=("sugar", "cheeni", "cane sugar", "white sugar"),
        search_tokens=("cane sugar", "sugar"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Sweeteners",),
    ),
    "jaggery": ConceptRule(
        canonical="jaggery",
        synonyms=("jaggery", "gud", "jaggery powder"),
        search_tokens=("jaggery",),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Sweeteners",),
    ),
    "poha": ConceptRule(
        canonical="poha",
        synonyms=("poha", "flattened rice", "chivda poha"),
        search_tokens=("rice poha", "poha"),
        allowed_categories=("staples-essentials",),
        allowed_subcategories=("Breakfast Grains",),
        blocked_subcategories=("Instant Meals",),
        blocked_terms=("poha cup",),
    ),
    "turmeric": ConceptRule(
        canonical="turmeric",
        synonyms=("turmeric", "haldi", "turmeric powder", "haldi powder"),
        search_tokens=("turmeric powder",),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Ground Spices",),
        default_pantry_staple=True,
    ),
    "chilli_powder": ConceptRule(
        canonical="chilli_powder",
        synonyms=("chilli powder", "chili powder", "lal mirch", "red chilli powder", "kashmiri mirch"),
        search_tokens=("chilli powder", "lal mirch"),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Ground Spices",),
        blocked_terms=("garlic sauce",),
        default_pantry_staple=True,
    ),
    "coriander_powder": ConceptRule(
        canonical="coriander_powder",
        synonyms=("coriander powder", "dhania powder", "dhaniya powder"),
        search_tokens=("coriander dhaniya powder", "coriander"),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Ground Spices",),
        default_pantry_staple=True,
    ),
    "cumin": ConceptRule(
        canonical="cumin",
        synonyms=("cumin", "jeera", "cumin seeds", "whole cumin"),
        search_tokens=("cumin seeds", "jeera"),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Whole Spices",),
        blocked_subcategories=("Dairy Drinks",),
        blocked_terms=("buttermilk",),
        default_pantry_staple=True,
    ),
    "garam_masala": ConceptRule(
        canonical="garam_masala",
        synonyms=("garam masala", "garam masala powder"),
        search_tokens=("garam masala",),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Blended Masalas",),
        default_pantry_staple=True,
    ),
    "kasuri_methi": ConceptRule(
        canonical="kasuri_methi",
        synonyms=("kasuri methi", "kasoori methi", "dried fenugreek leaves"),
        search_tokens=("kasuri methi",),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Herbs",),
    ),
    "cardamom": ConceptRule(
        canonical="cardamom",
        synonyms=("cardamom", "elaichi", "green cardamom"),
        search_tokens=("cardamom pods", "elaichi"),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Whole Spices",),
        blocked_terms=("chai", "rusk"),
    ),
    "black_pepper": ConceptRule(
        canonical="black_pepper",
        synonyms=("black pepper", "kali mirch", "peppercorns"),
        search_tokens=("black peppercorns",),
        allowed_categories=("cooking-oils-spices",),
        allowed_subcategories=("Whole Spices",),
        default_pantry_staple=True,
    ),
    "tomato": ConceptRule(
        canonical="tomato",
        synonyms=("tomato", "tomatoes", "tamatar", "fresh tomatoes"),
        search_tokens=("hybrid tomatoes", "tomatoes"),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Vegetables",),
        blocked_terms=("ketchup",),
        fresh_produce_only=True,
    ),
    "onion": ConceptRule(
        canonical="onion",
        synonyms=("onion", "onions", "pyaaz", "kanda", "red onions"),
        search_tokens=("cooking onions", "onions"),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Vegetables",),
        fresh_produce_only=True,
    ),
    "potato": ConceptRule(
        canonical="potato",
        synonyms=("potato", "potatoes", "aloo", "table potatoes"),
        search_tokens=("table potatoes", "potatoes"),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Vegetables",),
        blocked_subcategories=("Chips",),
        blocked_terms=("chips",),
        fresh_produce_only=True,
    ),
    "fresh_garlic": ConceptRule(
        canonical="fresh_garlic",
        synonyms=("garlic", "lehsun", "fresh garlic", "garlic cloves"),
        search_tokens=("fresh garlic",),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Vegetables",),
        blocked_subcategories=("Sauces",),
        blocked_terms=("chilli garlic sauce", "sauce"),
        fresh_produce_only=True,
    ),
    "fresh_ginger": ConceptRule(
        canonical="fresh_ginger",
        synonyms=("ginger", "adrak", "fresh ginger"),
        search_tokens=("fresh ginger",),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Vegetables",),
        blocked_subcategories=("Soft Drinks",),
        blocked_terms=("ginger ale",),
        fresh_produce_only=True,
    ),
    "fresh_lemon": ConceptRule(
        canonical="fresh_lemon",
        synonyms=("lemon", "nimbu", "fresh lemon", "lime"),
        search_tokens=("fresh lemon",),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Fruits", "Vegetables"),
        blocked_subcategories=("Dishwash", "Cleaners", "Soft Drinks", "Drink Mixes"),
        blocked_terms=("dishwash", "dishwashing", "toilet", "iced tea", "sparkling"),
        fresh_produce_only=True,
    ),
    "bread": ConceptRule(
        canonical="bread",
        synonyms=("bread", "sandwich bread", "brown bread", "multigrain bread"),
        search_tokens=("bread",),
        allowed_categories=("bakery-cereals",),
        allowed_subcategories=("Bread",),
    ),
    "pav": ConceptRule(
        canonical="pav",
        synonyms=("pav", "ladi pav", "buns"),
        search_tokens=("ladi pav", "buns"),
        allowed_categories=("bakery-cereals",),
        allowed_subcategories=("Buns & Pav",),
    ),
    "oats": ConceptRule(
        canonical="oats",
        synonyms=("oats", "rolled oats", "oatmeal"),
        search_tokens=("rolled oats", "oats"),
        allowed_categories=("bakery-cereals",),
        allowed_subcategories=("Cereals",),
    ),
    "banana": ConceptRule(
        canonical="banana",
        synonyms=("banana", "bananas", "kela"),
        search_tokens=("bananas",),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Fruits",),
        blocked_terms=("banana chips",),
    ),
    "apple": ConceptRule(
        canonical="apple",
        synonyms=("apple", "apples", "seb"),
        search_tokens=("apples",),
        allowed_categories=("fresh-produce",),
        allowed_subcategories=("Fruits",),
    ),
    "honey": ConceptRule(
        canonical="honey",
        synonyms=("honey", "shahad", "forest honey"),
        search_tokens=("honey",),
        allowed_categories=("bakery-cereals",),
        allowed_subcategories=("Spreads",),
    ),
    "tea": ConceptRule(
        canonical="tea",
        synonyms=("tea", "chai", "assam tea", "tea leaves", "chai patti", "green tea"),
        search_tokens=("tea", "chai"),
        allowed_categories=("beverages",),
        allowed_subcategories=("Tea",),
    ),
    "coffee": ConceptRule(
        canonical="coffee",
        synonyms=("coffee", "filter coffee", "instant coffee"),
        search_tokens=("coffee",),
        allowed_categories=("beverages",),
        allowed_subcategories=("Coffee",),
    ),
    "soap": ConceptRule(
        canonical="soap",
        synonyms=("soap", "bath soap", "sandalwood soap"),
        search_tokens=("bath soap", "soap"),
        allowed_categories=("personal-care",),
        allowed_subcategories=("Bath & Body",),
        requires_non_food=True,
    ),
    "chicken": ConceptRule(
        canonical="chicken",
        synonyms=("chicken", "chicken breast", "chicken thighs", "murgh"),
        search_tokens=("chicken",),
        allowed_categories=("fresh-produce", "meat-seafood"),
        allowed_subcategories=("Meat", "Poultry"),
    ),
}

# Build sorted longest-match lookup table for deterministic concept resolution.
_SYNONYM_INDEX: List[Tuple[str, str]] = sorted(
    (
        (syn.lower(), canonical)
        for canonical, rule in CONCEPT_RULES.items()
        for syn in rule.synonyms
    ),
    key=lambda pair: len(pair[0]),
    reverse=True,
)


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9\s]+", " ", (text or "").lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def resolve_concept(raw_term: str) -> Tuple[str, Optional[ConceptRule]]:
    """Map an ingredient/product query into its canonical grocery concept and matching rule."""
    norm = normalize_text(raw_term)
    if not norm:
        return "unknown", None

    # Special compound disambiguation before longest prefix loop
    if "garlic sauce" in norm:
        return "garlic_sauce", None
    if "hair oil" in norm:
        return "hair_oil", CONCEPT_RULES["hair_oil"]
    if "peanut butter" in norm:
        return "peanut_butter", CONCEPT_RULES["peanut_butter"]
    if "tea" in norm and "salt" not in norm:
        if "green tea" in norm or "chai" in norm or "assam" in norm or norm == "tea":
            return "tea", CONCEPT_RULES["tea"]

    padded = f" {norm} "
    for syn, canonical in _SYNONYM_INDEX:
        if f" {syn} " in padded:
            return canonical, CONCEPT_RULES[canonical]

    # Token fallback for plural/singular variance
    tokens = norm.split()
    for syn, canonical in _SYNONYM_INDEX:
        if syn in tokens:
            return canonical, CONCEPT_RULES[canonical]

    return norm.replace(" ", "_"), None


def is_food_compatible(dietary_tags: List[str], dietary_preferences: List[str], category_slug: Optional[str] = None) -> bool:
    """Enforce food-safety & customer dietary restrictions deterministically."""
    tags = {t.strip().upper() for t in dietary_tags if t}
    prefs = {p.strip().lower() for p in dietary_preferences if p}

    if "non_food" in tags or "NON_FOOD" in tags:
        return False

    if {"vegetarian", "veg"} & prefs:
        if "EGGETARIAN" in tags or "NON_VEG" in tags:
            return False

    if "vegan" in prefs:
        if "EGGETARIAN" in tags or category_slug == "dairy-breakfast":
            return False

    if {"gluten_free", "gluten-free", "gluten free"} & prefs:
        if tags and "GLUTEN_FREE" not in tags:
            return False

    return True
