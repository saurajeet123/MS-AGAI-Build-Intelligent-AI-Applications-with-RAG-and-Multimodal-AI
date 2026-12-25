"""Local food references and lightweight natural-language meal parsing."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Food:
    name: str
    aliases: tuple[str, ...]
    calories: float
    protein: float
    carbs: float
    fat: float


# Nutrients are approximate values per 100 g of prepared food.
FOODS = (
    Food("chicken curry", ("chicken curry", "chicken masala", "murgh curry"), 175, 18, 5, 9),
    Food("chicken breast", ("chicken breast", "grilled chicken", "roast chicken"), 165, 31, 0, 3.6),
    Food("dal", ("dal", "daal", "lentil curry", "lentils"), 116, 9, 20, 0.4),
    Food("rice", ("rice", "cooked rice", "white rice", "basmati rice"), 130, 2.7, 28, 0.3),
    Food("roti", ("roti", "chapati", "phulka"), 297, 9, 52, 7),
    Food("paneer curry", ("paneer curry", "shahi paneer", "paneer masala"), 220, 12, 8, 16),
    Food("paneer", ("paneer",), 265, 18, 3.6, 20),
    Food("chana masala", ("chana masala", "chole", "chickpea curry"), 165, 8, 27, 3),
    Food("vegetable curry", ("vegetable curry", "mixed veg", "mixed vegetable curry", "sabzi"), 110, 3, 14, 5),
    Food("idli", ("idli", "idlis"), 58, 2, 12, 0.4),
    Food("dosa", ("dosa", "plain dosa"), 168, 4, 28, 4),
    Food("sambar", ("sambar",), 70, 4, 10, 2),
    Food("poha", ("poha", "kanda poha"), 130, 3, 24, 3),
    Food("upma", ("upma",), 150, 4, 25, 4),
    Food("oatmeal", ("oatmeal", "porridge", "oats"), 71, 2.5, 12, 1.5),
    Food("egg", ("egg", "eggs", "boiled egg", "omelette", "omelet"), 155, 13, 1.1, 11),
    Food("salad", ("salad", "green salad"), 35, 2, 7, 0.4),
    Food("yogurt", ("yogurt", "curd", "plain yoghurt"), 61, 3.5, 4.7, 3.3),
    Food("banana", ("banana", "bananas"), 89, 1.1, 23, 0.3),
    Food("apple", ("apple", "apples"), 52, 0.3, 14, 0.2),
    Food("bread", ("bread", "toast"), 265, 9, 49, 3.2),
    Food("pasta", ("pasta", "spaghetti"), 157, 5.8, 31, 0.9),
    Food("pizza", ("pizza",), 266, 11, 33, 10),
    Food("burger", ("burger", "hamburger"), 250, 13, 30, 9),
    Food("biryani", ("biryani", "chicken biryani", "veg biryani"), 180, 8, 25, 6),
)

_NUMBER_WORDS = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
}
_MEASURE_GRAMS = {
    "g": 1,
    "gram": 1,
    "grams": 1,
    "kg": 1000,
    "oz": 28.35,
    "ounce": 28.35,
    "ounces": 28.35,
    "lb": 453.6,
    "lbs": 453.6,
    "pound": 453.6,
    "pounds": 453.6,
    "cup": 180,
    "cups": 180,
    "tbsp": 15,
    "tablespoon": 15,
    "tablespoons": 15,
    "tsp": 5,
    "teaspoon": 5,
    "teaspoons": 5,
}


def _quantity(text: str, aliases: tuple[str, ...], default_grams: float) -> tuple[float, bool]:
    """Find an explicit quantity adjacent to an alias, otherwise use a serving default."""
    for alias in sorted(aliases, key=len, reverse=True):
        pattern = rf"(?P<amount>\d+(?:\.\d+)?|a|an|one|two|three|four)\s*(?P<unit>g|grams?|kg|oz|ounces?|lbs?|pounds?)?\s+(?:of\s+)?{re.escape(alias)}\b"
        match = re.search(pattern, text)
        if match:
            amount = _NUMBER_WORDS.get(match.group("amount"), None)
            if amount is None:
                amount = float(match.group("amount"))
            unit = match.group("unit")
            if unit in _MEASURE_GRAMS:
                return amount * _MEASURE_GRAMS[unit], True
            return amount * default_grams, True
        # "two idlis", "3 eggs", etc.
        match = re.search(rf"\b(?P<amount>\d+(?:\.\d+)?|a|an|one|two|three|four)\s+{re.escape(alias)}\b", text)
        if match:
            amount = _NUMBER_WORDS.get(match.group("amount"), None)
            amount = float(match.group("amount")) if amount is None else amount
            return amount * default_grams, True
    return default_grams, False


def parse_meal(description: str) -> list[dict]:
    """Map recognized food mentions to estimated gram portions and nutrient totals."""
    text = re.sub(r"\s+", " ", description.lower()).strip()
    parsed = []
    has_paneer_curry = bool(re.search(r"\b(?:paneer curry|shahi paneer|paneer masala)\b", text))
    for food in FOODS:
        if food.name == "paneer" and has_paneer_curry:
            continue
        matched_aliases = tuple(alias for alias in food.aliases if re.search(rf"\b{re.escape(alias)}\b", text))
        if not matched_aliases:
            continue
        default = 150.0
        if food.name in {"rice", "dal", "chicken curry", "vegetable curry", "paneer curry", "chana masala", "sambar", "biryani", "oatmeal", "pasta"}:
            default = 200.0
        elif food.name in {"roti", "idli", "dosa", "egg", "banana", "apple", "bread"}:
            default = 60.0 if food.name in {"roti", "dosa", "bread"} else 50.0
        portion, explicit = _quantity(text, matched_aliases, default)
        parsed.append({
            "name": food.name,
            "grams": portion,
            "explicit_portion": explicit,
            "calories": food.calories * portion / 100,
            "protein": food.protein * portion / 100,
            "carbs": food.carbs * portion / 100,
            "fat": food.fat * portion / 100,
        })
    return parsed


def combine_items(items: list[dict], description: str, source: str = "local") -> dict:
    """Build the consistent public estimate from parsed portions."""
    totals = {key: round(sum(item[key] for item in items), 1) for key in ("calories", "protein", "carbs", "fat")}
    names = [item["name"] for item in items]
    has_portions = all(item["explicit_portion"] for item in items)
    note = "Approximate estimate based on local prepared-food references"
    if not has_portions:
        note += " and typical serving sizes"
    note += "; actual values vary with recipe and preparation."
    return {
        "name": description.strip() or ", ".join(names),
        **totals,
        "note": note,
        "source": source,
        "confidence": "medium" if has_portions else "low",
    }
