"""Optional nutrition API and LLM provider integrations."""

import json
import os
from typing import Any

import requests
from dotenv import load_dotenv


REQUEST_TIMEOUT = 12
load_dotenv()


def _number(value: Any) -> float:
    return round(float(value or 0), 1)


def _api_estimate(payload: dict, description: str, source: str) -> dict:
    return {
        "name": description.strip(),
        "calories": _number(payload.get("calories")),
        "protein": _number(payload.get("protein_g", payload.get("protein"))),
        "carbs": _number(payload.get("carbohydrates_total_g", payload.get("carbohydrates"))),
        "fat": _number(payload.get("fat_total_g", payload.get("fat"))),
        "note": "Estimate returned by a nutrition lookup; recipe and serving details may differ.",
        "source": source,
        "confidence": "medium",
    }


def api_ninjas_estimate(description: str) -> dict | None:
    key = os.getenv("API_NINJAS_KEY")
    if not key:
        return None
    response = requests.get(
        "https://api.api-ninjas.com/v1/nutrition",
        params={"query": description},
        headers={"X-Api-Key": key},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    foods = response.json()
    if not isinstance(foods, list) or not foods:
        return None
    totals = {
        "calories": sum(_number(item.get("calories")) for item in foods),
        "protein_g": sum(_number(item.get("protein_g")) for item in foods),
        "carbohydrates_total_g": sum(_number(item.get("carbohydrates_total_g")) for item in foods),
        "fat_total_g": sum(_number(item.get("fat_total_g")) for item in foods),
    }
    return _api_estimate(totals, description, "api_ninjas")


def usda_estimate(description: str) -> dict | None:
    key = os.getenv("USDA_API_KEY")
    if not key:
        return None
    response = requests.get(
        "https://api.nal.usda.gov/fdc/v1/foods/search",
        params={"query": description, "pageSize": 1, "api_key": key},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    foods = response.json().get("foods", [])
    if not foods:
        return None
    nutrients = {item.get("nutrientName"): item.get("value", 0) for item in foods[0].get("foodNutrients", [])}
    return {
        "name": description.strip(),
        "calories": _number(nutrients.get("Energy")),
        "protein": _number(nutrients.get("Protein")),
        "carbs": _number(nutrients.get("Carbohydrate, by difference")),
        "fat": _number(nutrients.get("Total lipid (fat)")),
        "note": "USDA food-database match; serving size is based on the first search result.",
        "source": "usda",
        "confidence": "low",
    }


def open_food_facts_estimate(description: str) -> dict | None:
    response = requests.get(
        "https://world.openfoodfacts.org/cgi/search.pl",
        params={"search_terms": description, "search_simple": 1, "action": "process", "json": 1, "page_size": 1},
        headers={"User-Agent": "NutriWise/1.0 (local nutrition estimate app)"},
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    products = response.json().get("products", [])
    if not products:
        return None
    nutrients = products[0].get("nutriments", {})
    if not nutrients:
        return None
    return {
        "name": description.strip(),
        "calories": _number(nutrients.get("energy-kcal_100g")),
        "protein": _number(nutrients.get("proteins_100g")),
        "carbs": _number(nutrients.get("carbohydrates_100g")),
        "fat": _number(nutrients.get("fat_100g")),
        "note": "Open Food Facts result per 100 g; serving size and product match may differ.",
        "source": "open_food_facts",
        "confidence": "low",
    }


def _clean_llm_result(text: str, description: str, source: str) -> dict | None:
    try:
        data = json.loads(text)
        if isinstance(data, dict) and isinstance(data.get("estimate"), dict):
            data = data["estimate"]
        return {
            "name": str(data.get("name") or description.strip()),
            "calories": _number(data.get("calories")),
            "protein": _number(data.get("protein")),
            "carbs": _number(data.get("carbs")),
            "fat": _number(data.get("fat")),
            "note": str(data.get("note") or "AI-generated nutrition estimate; treat as approximate."),
            "source": source,
            "confidence": data.get("confidence", "low") if data.get("confidence") in {"high", "medium", "low"} else "low",
        }
    except (ValueError, TypeError, AttributeError):
        return None


def _prompt(description: str) -> str:
    return (
        "Estimate calories and macronutrients for this entire meal description. "
        "Return only a JSON object with name, calories, protein, carbs, fat, note, confidence. "
        "Use calories and grams, make sensible serving-size assumptions, and explain uncertainty briefly. "
        f"Meal: {description}"
    )


def openai_estimate(description: str) -> dict | None:
    """Estimate a meal with the configured OpenAI chat-completions endpoint."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    endpoint = os.getenv("OPENAI_CHAT_COMPLETIONS_URL")
    if not endpoint:
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        endpoint = f"{base_url}/chat/completions"
    response = requests.post(
        endpoint,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            "messages": [{"role": "user", "content": _prompt(description)}],
            "response_format": {"type": "json_object"},
        },
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    text = response.json()["choices"][0]["message"]["content"]
    return _clean_llm_result(text, description, "openai")
