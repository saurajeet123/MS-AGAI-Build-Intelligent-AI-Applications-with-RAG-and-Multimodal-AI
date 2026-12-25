# NutriWise Calorie Tracker — Project Report

## Introduction

NutriWise reduces the friction of nutrition tracking by letting a person describe a meal rather than search a food catalog and enter ingredients one by one. The application estimates calories, protein, carbohydrates, and fat, then maintains a locally stored daily meal log. The business value is a faster, lower-friction user experience; estimates remain approximate and should not be used for clinical decisions.

## Implementation Overview

The estimator follows a staged workflow:

1. A local prepared-food table recognizes common foods and Indian meals and scales reference nutrients by parsed portions or typical serving defaults.
2. For unrecognized descriptions, the app tries configured nutrition services in order: API Ninjas, USDA FoodData Central, then Open Food Facts.
3. If those stages do not return a usable result, the configured OpenAI chat-completions endpoint is tried as the only LLM provider.
4. If OpenAI is unconfigured or unavailable, a low-confidence rough placeholder is returned rather than stopping the UI.

All stages normalize to the same Pydantic-validated shape: name, calories, protein, carbs, fat, note, source, and confidence. The note communicates assumptions and variability. The Gradio interface separates estimate, save, and delete actions and displays a daily calorie total with the saved meal table.

Meal persistence uses a JSON file (`data/meals.json`) rather than a database. New records include a UUID, ISO date, timezone-aware creation timestamp, and the complete estimate; writes use a temporary file followed by atomic replacement.

## Results

The included tests exercise local portion scaling, duplicate-food avoidance, normalized result fields, API-to-OpenAI fallback behavior, OpenAI response normalization, and JSON log insertion/filtering/deletion. Example inputs include “2 idlis with 1 banana” and “a bowl of dal and rice.” Run the app locally to view generated nutrition estimates and daily tracking output in the Gradio workflow.

## Conclusion

The prototype demonstrates natural-language meal estimation, local-first reliability, optional provider fallbacks, and lightweight daily tracking. Nutrition values from a compact table or language model can differ substantially from actual recipes, cooking fats, brands, and serving sizes. Future work could add richer portion parsing, a verified recipe database, user-defined recipes, explicit API provenance, confidence calibration, and deployment/privacy review before production use.
