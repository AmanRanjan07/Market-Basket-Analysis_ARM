"""Curated Indian supermarket meal & breakfast templates with serving scaling."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

from .normalization import resolve_concept
from .schemas import IngredientDemand


@dataclass(frozen=True)
class RecipeItemSpec:
    name: str
    concept: str
    qty_per_serving: Optional[float]
    unit: Optional[str]
    fallback_display: str = "As needed"
    required: bool = True
    pantry: bool = False


CURATED_RECIPES: Dict[str, List[RecipeItemSpec]] = {
    "paneer butter masala": [
        RecipeItemSpec("Fresh Malai Paneer", "paneer", 75.0, "g", required=True),
        RecipeItemSpec("Fresh Red Tomatoes", "tomato", 150.0, "g", required=True),
        RecipeItemSpec("Red Onions", "onion", 100.0, "g", required=True),
        RecipeItemSpec("Salted Table Butter", "butter", 20.0, "g", required=True),
        RecipeItemSpec("Cooking Cream", "cream", 40.0, "ml", required=False),
        RecipeItemSpec("Garam Masala", "garam_masala", 5.0, "g", required=True, pantry=True),
        RecipeItemSpec("Kashmiri Lal Mirch Chilli Powder", "chilli_powder", 5.0, "g", required=True, pantry=True),
        RecipeItemSpec("Kasuri Methi Leaves", "kasuri_methi", 5.0, "g", required=False),
        RecipeItemSpec("Iodized Salt", "salt", 3.0, "g", required=True, pantry=True),
    ],
    "dal tadka": [
        RecipeItemSpec("Unpolished Toor Dal (Arhar)", "toor_dal", 80.0, "g", required=True),
        RecipeItemSpec("Fresh Red Tomatoes", "tomato", 75.0, "g", required=True),
        RecipeItemSpec("Red Onions", "onion", 65.0, "g", required=True),
        RecipeItemSpec("Desi Cow Ghee", "ghee", 15.0, "ml", required=True),
        RecipeItemSpec("Whole Cumin Seeds (Jeera)", "cumin", 5.0, "g", required=True, pantry=True),
        RecipeItemSpec("Turmeric (Haldi) Powder", "turmeric", 3.0, "g", required=True, pantry=True),
        RecipeItemSpec("Iodized Salt", "salt", 3.0, "g", required=True, pantry=True),
    ],
    "vegetable biryani": [
        RecipeItemSpec("Aged Basmati Rice", "rice", 125.0, "g", required=True),
        RecipeItemSpec("Fresh Malai Paneer", "paneer", 60.0, "g", required=False),
        RecipeItemSpec("Red Onions", "onion", 110.0, "g", required=True),
        RecipeItemSpec("Table Potatoes", "potato", 90.0, "g", required=True),
        RecipeItemSpec("Desi Cow Ghee", "ghee", 15.0, "ml", required=True),
        RecipeItemSpec("Set Curd (Dahi)", "curd", 60.0, "g", required=False),
        RecipeItemSpec("Garam Masala", "garam_masala", 5.0, "g", required=True, pantry=True),
    ],
    "rajma chawal": [
        RecipeItemSpec("Kashmiri Red Rajma", "rajma", 90.0, "g", required=True),
        RecipeItemSpec("Aged Basmati Rice", "rice", 120.0, "g", required=True),
        RecipeItemSpec("Fresh Red Tomatoes", "tomato", 100.0, "g", required=True),
        RecipeItemSpec("Red Onions", "onion", 80.0, "g", required=True),
        RecipeItemSpec("Cooking Oil", "cooking_oil", 15.0, "ml", required=True, pantry=True),
        RecipeItemSpec("Whole Cumin Seeds (Jeera)", "cumin", 4.0, "g", required=True, pantry=True),
    ],
    "chole masala": [
        RecipeItemSpec("Kabuli Chana Chickpeas", "kabuli_chana", 90.0, "g", required=True),
        RecipeItemSpec("Fresh Red Tomatoes", "tomato", 100.0, "g", required=True),
        RecipeItemSpec("Red Onions", "onion", 80.0, "g", required=True),
        RecipeItemSpec("Cooking Oil", "cooking_oil", 15.0, "ml", required=True, pantry=True),
        RecipeItemSpec("Garam Masala", "garam_masala", 5.0, "g", required=True, pantry=True),
        RecipeItemSpec("Coriander Dhaniya Powder", "coriander_powder", 5.0, "g", required=True, pantry=True),
    ],
    "poha breakfast": [
        RecipeItemSpec("Thick Flattened Rice Poha", "poha", 70.0, "g", required=True),
        RecipeItemSpec("Red Onions", "onion", 40.0, "g", required=True),
        RecipeItemSpec("Table Potatoes", "potato", 50.0, "g", required=False),
        RecipeItemSpec("Cooking Oil", "cooking_oil", 10.0, "ml", required=True, pantry=True),
        RecipeItemSpec("Turmeric (Haldi) Powder", "turmeric", 2.0, "g", required=True, pantry=True),
        RecipeItemSpec("Iodized Salt", "salt", 2.0, "g", required=True, pantry=True),
    ],
    "healthy high-protein veg breakfast": [
        RecipeItemSpec("Rolled Oats", "oats", 60.0, "g", required=True),
        RecipeItemSpec("Toned Fresh Milk", "milk", 200.0, "ml", required=True),
        RecipeItemSpec("Unsweetened Peanut Butter", "peanut_butter", 30.0, "g", required=True),
        RecipeItemSpec("Fresh Bananas", "banana", 1.0, "pcs", required=True),
        RecipeItemSpec("Fresh Malai Paneer", "paneer", 60.0, "g", required=False),
        RecipeItemSpec("Forest Honey", "honey", 15.0, "g", required=False),
    ],
    "masala chai breakfast": [
        RecipeItemSpec("Assam Tea Leaves", "tea", 10.0, "g", required=True),
        RecipeItemSpec("Toned Fresh Milk", "milk", 150.0, "ml", required=True),
        RecipeItemSpec("Cane Sugar", "sugar", 15.0, "g", required=True, pantry=True),
        RecipeItemSpec("Whole Wheat Brown Bread", "bread", 80.0, "g", required=True),
        RecipeItemSpec("Salted Table Butter", "butter", 15.0, "g", required=False),
    ],
    "aloo paratha": [
        RecipeItemSpec("Whole Wheat Chakki Atta", "atta", 120.0, "g", required=True),
        RecipeItemSpec("Table Potatoes", "potato", 150.0, "g", required=True),
        RecipeItemSpec("Red Onions", "onion", 50.0, "g", required=False),
        RecipeItemSpec("Desi Cow Ghee", "ghee", 15.0, "ml", required=True),
        RecipeItemSpec("Set Curd (Dahi)", "curd", 80.0, "g", required=False),
        RecipeItemSpec("Iodized Salt", "salt", 2.0, "g", required=True, pantry=True),
    ],
    "butter chicken": [
        RecipeItemSpec("Fresh Chicken", "chicken", 200.0, "g", required=True),
        RecipeItemSpec("Fresh Red Tomatoes", "tomato", 150.0, "g", required=True),
        RecipeItemSpec("Salted Table Butter", "butter", 25.0, "g", required=True),
        RecipeItemSpec("Fresh Garlic", "fresh_garlic", 15.0, "g", required=True),
        RecipeItemSpec("Cooking Cream", "cream", 40.0, "ml", required=False),
        RecipeItemSpec("Garam Masala", "garam_masala", 5.0, "g", required=True, pantry=True),
    ],
}

DISH_ALIASES: Dict[str, str] = {
    "pbm": "paneer butter masala",
    "paneer makhani": "paneer butter masala",
    "tadka dal": "dal tadka",
    "toor dal": "dal tadka",
    "veg biryani": "vegetable biryani",
    "biryani": "vegetable biryani",
    "chole": "chole masala",
    "rajma": "rajma chawal",
    "poha": "poha breakfast",
    "chai breakfast": "masala chai breakfast",
    "chai & snacks": "masala chai breakfast",
    "high protein breakfast": "healthy high-protein veg breakfast",
    "high-protein veg breakfast": "healthy high-protein veg breakfast",
    "protein breakfast": "healthy high-protein veg breakfast",
    "healthy veg breakfast": "healthy high-protein veg breakfast",
    "vegetarian breakfast": "healthy high-protein veg breakfast",
    "veg breakfast": "healthy high-protein veg breakfast",
    "oats breakfast": "healthy high-protein veg breakfast",
}


def find_curated_dish_key(text: str) -> Optional[str]:
    low = (text or "").lower().strip()
    for key in CURATED_RECIPES:
        if key in low or low in key:
            return key
    for alias, canonical_dish in DISH_ALIASES.items():
        if alias in low:
            return canonical_dish
    return None


def find_all_curated_dishes(text: str) -> List[str]:
    low = (text or "").lower()
    matched: List[str] = []
    for key in CURATED_RECIPES:
        if key in low:
            matched.append(key)
    for alias, canonical_dish in DISH_ALIASES.items():
        if alias in low and canonical_dish not in matched:
            matched.append(canonical_dish)
    return matched


def scale_recipe_specs(dish_key: str, servings: int) -> List[IngredientDemand]:
    specs = CURATED_RECIPES.get(dish_key, [])
    demands: List[IngredientDemand] = []
    safe_servings = max(1, min(servings, 20))
    for sp in specs:
        if sp.qty_per_serving is not None and sp.unit:
            total = round(sp.qty_per_serving * safe_servings, 2)
            display = f"{int(total) if float(total).is_integer() else total} {sp.unit}"
        else:
            total = None
            display = sp.fallback_display
        demands.append(
            IngredientDemand(
                name=sp.name,
                normalizedConcept=sp.concept,
                quantityValue=total,
                quantityUnit=sp.unit,
                displayQuantity=display,
                required=sp.required,
                isPantryStaple=sp.pantry,
            )
        )
    return demands


def parse_generic_dish_demands(dish_name: str, servings: int) -> List[IngredientDemand]:
    """Generate transparent baseline demands when dish is outside curated recipes."""
    safe_servings = max(1, min(servings, 20))
    tokens = [t.strip(".,!?") for t in dish_name.lower().split() if len(t) > 2]
    demands: List[IngredientDemand] = []
    seen_concepts = set()

    for tok in tokens:
        concept, rule = resolve_concept(tok)
        if rule and concept not in seen_concepts:
            seen_concepts.add(concept)
            demands.append(
                IngredientDemand(
                    name=tok.title(),
                    normalizedConcept=concept,
                    quantityValue=float(safe_servings * 100) if concept not in {"salt", "turmeric"} else 10.0,
                    quantityUnit="g",
                    displayQuantity=f"{safe_servings * 100} g" if concept not in {"salt", "turmeric"} else "10 g",
                    required=True,
                )
            )
    if not demands:
        demands.append(
            IngredientDemand(
                name=dish_name.strip().title(),
                normalizedConcept=resolve_concept(dish_name)[0],
                quantityValue=float(safe_servings * 150),
                quantityUnit="g",
                displayQuantity=f"{safe_servings * 150} g",
                required=True,
            )
        )

    for staple_name, concept, qty in (
        ("Fresh Red Tomatoes", "tomato", safe_servings * 75),
        ("Red Onions", "onion", safe_servings * 65),
        ("Cooking Oil", "cooking_oil", safe_servings * 15),
    ):
        if concept not in seen_concepts:
            demands.append(
                IngredientDemand(
                    name=staple_name,
                    normalizedConcept=concept,
                    quantityValue=float(qty),
                    quantityUnit="ml" if concept == "cooking_oil" else "g",
                    displayQuantity=f"{qty} {'ml' if concept == 'cooking_oil' else 'g'}",
                    required=True,
                    isPantryStaple=concept == "cooking_oil",
                )
            )
    return demands
