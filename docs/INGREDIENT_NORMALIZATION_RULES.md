# BasketIQ Phase 8 — Indian Grocery Normalization & Non-Equivalence Rules (`docs/INGREDIENT_NORMALIZATION_RULES.md`)

**Module:** `ai-service/assistant_engine/normalization.py`

---

## 1. Bidirectional Synonym Mapping

Common Indian kitchen and supermarket phrasing maps cleanly onto BasketIQ's 180-SKU catalogue taxonomy:
- Spices & Herbs: `haldi -> turmeric`, `jeera -> cumin`, `dhania / dhaniya -> coriander_powder`, `lal mirch -> chilli_powder`, `elaichi -> cardamom`, `kasoori methi -> kasuri_methi`, `kali mirch -> black_pepper`.
- Staples & Flours: `atta / gehu atta -> atta`, `maida -> maida`, `besan -> besan`, `arhar / tur dal -> toor_dal`, `kabuli chana / chole -> kabuli_chana`, `chawal / basmati -> rice`, `namak / sendha namak -> salt`, `cheeni -> sugar`, `gud -> jaggery`, `dahi -> curd`, `makhan -> butter`, `doodh -> milk`.
- Fresh Produce: `tamatar -> tomato`, `pyaaz / kanda -> onion`, `aloo -> potato`, `adrak -> fresh_ginger`, `lehsun -> fresh_garlic`, `nimbu -> fresh_lemon`.

## 2. Explicit Negative Non-Equivalence Rules

To eliminate substring collisions observed in the Phase 8 audit, concept rules enforce `allowed_categories`, `allowed_subcategories`, `blocked_subcategories`, and `blocked_terms`, **plus** require an explicit concept token/synonym hit inside candidate product names:

| Concept | Allowed Target | Explicitly Blocked Collisions |
|---|---|---|
| `salt` | `staples-essentials` / `Salts` (`BIQ-020`, `BIQ-021`) | Salted Butter, Salted Potato Chips, Sea Salt Chips, Salted Crackers, Popcorn, Peanuts, Makhana |
| `cooking_oil` | `cooking-oils-spices` / `Oils` (`BIQ-091..094`, `BIQ-096`) | Coconut Hair Oil (`NON_FOOD`), Bath Soap, Potato/Banana Chips, Olive Oil Crackers |
| `milk` | `dairy-breakfast` / `Milk` (`BIQ-051..053`) | Belgian Chocolate Milk, Kesar Badam Flavoured Milk, Milk Powder |
| `butter` | `dairy-breakfast` / `Butter` (`BIQ-054..056`) | Peanut Butter, Butter Cookies, Butter Popcorn |
| `fresh_garlic` | `fresh-produce` / `Vegetables` | Spicy Red Chilli Garlic Sauce (`Sauces`) — returns `UNMATCHED` if raw garlic absent |
| `fresh_lemon` | `fresh-produce` / `Fruits` | Active Lemon Dishwash (`NON_FOOD`), Toilet Cleaner, Lemon Iced Tea, Sparkling Drink |
| `fresh_ginger` | `fresh-produce` / `Vegetables` | Spiced Ginger Ale Can (`Soft Drinks`) |

All edible and meal-planning searches reject items carrying `NON_FOOD` (`household-essentials`, `personal-care`) unless non-food items (`bath soap`, `hair oil`) are explicitly requested.
