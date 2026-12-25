import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

from nutriwise.estimator import estimate_meal
from nutriwise.foods import parse_meal
from nutriwise import providers
from nutriwise.storage import delete_meal, list_meals, save_meal


class MealParserTests(unittest.TestCase):
    def test_explicit_servings_are_scaled(self):
        foods = parse_meal("2 idlis with 1 banana")
        self.assertEqual([food["name"] for food in foods], ["idli", "banana"])
        self.assertAlmostEqual(foods[0]["grams"], 100)
        self.assertTrue(all(food["explicit_portion"] for food in foods))

    def test_specific_paneer_dish_is_not_double_counted(self):
        foods = parse_meal("one serving of paneer curry")
        self.assertEqual([food["name"] for food in foods], ["paneer curry"])


class EstimatorTests(unittest.TestCase):
    def test_local_estimate_has_normalized_fields(self):
        result = estimate_meal("a bowl of dal and rice")
        self.assertEqual(
            set(result),
            {"name", "calories", "protein", "carbs", "fat", "note", "source", "confidence"},
        )
        self.assertEqual(result["source"], "local")
        self.assertGreater(result["calories"], 0)

    def test_api_then_openai_then_rough_fallback(self):
        with patch("nutriwise.estimator.providers.api_ninjas_estimate", return_value=None), \
             patch("nutriwise.estimator.providers.usda_estimate", return_value=None), \
             patch("nutriwise.estimator.providers.open_food_facts_estimate", return_value=None), \
             patch("nutriwise.estimator.providers.openai_estimate", return_value=None):
            result = estimate_meal("a homemade lentil-and-gourd stew")
        self.assertEqual(result["source"], "rough_fallback")
        self.assertEqual(result["confidence"], "low")

    def test_openai_uses_configured_chat_completions_endpoint(self):
        response = Mock()
        response.json.return_value = {
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "name": "unlisted meal",
                        "calories": 320,
                        "protein": 18,
                        "carbs": 35,
                        "fat": 11,
                        "note": "Approximate estimate",
                        "confidence": "low",
                    })
                }
            }]
        }
        with patch.dict("os.environ", {
            "OPENAI_API_KEY": "test-key",
            "OPENAI_CHAT_COMPLETIONS_URL": "https://example.test/v1/chat/completions",
            "OPENAI_MODEL": "test-model",
        }), patch("nutriwise.providers.requests.post", return_value=response) as post:
            result = providers.openai_estimate("unlisted meal")

        self.assertEqual(result["source"], "openai")
        self.assertEqual(result["calories"], 320)
        self.assertEqual(post.call_args.args[0], "https://example.test/v1/chat/completions")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "test-model")

    def test_first_successful_provider_wins(self):
        provider_result = {
            "name": "unlisted dish", "calories": 300, "protein": 14, "carbs": 30, "fat": 10,
            "note": "API estimate", "source": "api_ninjas", "confidence": "medium",
        }
        with patch("nutriwise.estimator.providers.api_ninjas_estimate", return_value=provider_result), \
             patch("nutriwise.estimator.providers.usda_estimate") as later_provider:
            result = estimate_meal("unlisted dish")
        self.assertEqual(result["source"], "api_ninjas")
        later_provider.assert_not_called()


class MealStorageTests(unittest.TestCase):
    def test_save_filter_and_delete(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "meals.json"
            older = save_meal({"name": "older", "calories": 150}, path)
            newer = save_meal({"name": "newer", "calories": 250}, path)

            self.assertEqual(list_meals(path=path)[0]["id"], newer["id"])
            self.assertTrue(older["id"])
            self.assertTrue(older["created_at"])
            self.assertEqual(older["date"], date.today().isoformat())
            self.assertEqual(len(list_meals(day=date.today(), path=path)), 2)
            self.assertEqual(list_meals(day=date.today() - timedelta(days=1), path=path), [])

            self.assertTrue(delete_meal(newer["id"], path))
            self.assertFalse(delete_meal(newer["id"], path))
            with path.open(encoding="utf-8") as file:
                self.assertEqual([item["name"] for item in json.load(file)], ["older"])


if __name__ == "__main__":
    unittest.main()
