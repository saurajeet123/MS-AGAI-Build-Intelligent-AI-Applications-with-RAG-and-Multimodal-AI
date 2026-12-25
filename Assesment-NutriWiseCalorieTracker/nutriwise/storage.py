"""JSON-file persistence for local meal logs."""

import json
import os
from datetime import date, datetime
from pathlib import Path
from uuid import uuid4

DEFAULT_MEALS_FILE = Path(__file__).resolve().parent.parent / "data" / "meals.json"


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)
    if not isinstance(data, list):
        raise ValueError(f"Meal log at {path} must contain a JSON list.")
    return data


def list_meals(day: date | None = None, path: Path = DEFAULT_MEALS_FILE) -> list[dict]:
    meals = _read(Path(path))
    if day is None:
        return meals
    return [meal for meal in meals if meal.get("date") == day.isoformat()]


def save_meal(estimate: dict, path: Path = DEFAULT_MEALS_FILE) -> dict:
    record = dict(estimate)
    record.update({
        "id": str(uuid4()),
        "date": date.today().isoformat(),
        "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    })
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    meals = _read(target)
    meals.insert(0, record)
    temporary = target.with_name(target.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(meals, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()
    return record


def delete_meal(meal_id: str, path: Path = DEFAULT_MEALS_FILE) -> bool:
    target = Path(path)
    meals = _read(target)
    kept = [meal for meal in meals if meal.get("id") != meal_id]
    if len(kept) == len(meals):
        return False
    temporary = target.with_name(target.name + ".tmp")
    try:
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(kept, file, ensure_ascii=False, indent=2)
            file.write("\n")
        os.replace(temporary, target)
    finally:
        if temporary.exists():
            temporary.unlink()
    return True
