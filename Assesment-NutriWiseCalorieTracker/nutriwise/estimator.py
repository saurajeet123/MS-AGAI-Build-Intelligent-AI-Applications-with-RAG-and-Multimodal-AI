"""Multi-stage meal estimation pipeline."""

import logging

from pydantic import ValidationError

from .foods import combine_items, parse_meal
from .models import NutritionEstimate
from . import providers

logger = logging.getLogger(__name__)


def _validate(payload: dict) -> dict:
    return NutritionEstimate.model_validate(payload).model_dump()


def estimate_meal(description: str) -> dict:
    """Estimate a meal with local references, nutrition APIs, then OpenAI."""
    meal = (description or "").strip()
    if not meal:
        raise ValueError("Enter a meal description before estimating.")

    items = parse_meal(meal)
    if items:
        return _validate(combine_items(items, meal))

    stages = (
        ("api_ninjas", providers.api_ninjas_estimate),
        ("usda", providers.usda_estimate),
        ("open_food_facts", providers.open_food_facts_estimate),
        ("openai", providers.openai_estimate),
    )
    for source, provider in stages:
        try:
            result = provider(meal)
            if result is not None:
                return _validate(result)
        except (ValidationError, ValueError, TypeError, KeyError) as error:
            logger.warning("%s returned an unusable estimate: %s", source, error)
        except Exception as error:
            # Optional providers are independent; outages should not prevent later fallbacks.
            logger.warning("%s provider unavailable: %s", source, error)

    return _validate({
        "name": meal,
        "calories": 400,
        "protein": 20,
        "carbs": 45,
        "fat": 15,
        "note": "Rough placeholder for an unrecognized meal; confirm ingredients and portion sizes.",
        "source": "rough_fallback",
        "confidence": "low",
    })
