"""Validated nutrition estimate models."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NutritionEstimate(BaseModel):
    """Normalized nutrition values for one described meal."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    calories: float = Field(ge=0)
    protein: float = Field(ge=0)
    carbs: float = Field(ge=0)
    fat: float = Field(ge=0)
    note: str = Field(min_length=1)
    source: Literal["local", "api_ninjas", "usda", "open_food_facts", "openai", "rough_fallback"]
    confidence: Literal["high", "medium", "low"] = "medium"
