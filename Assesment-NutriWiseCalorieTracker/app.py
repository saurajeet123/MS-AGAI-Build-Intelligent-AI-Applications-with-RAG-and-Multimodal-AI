"""Start the NutriWise Gradio calorie tracker."""

from datetime import date

import gradio as gr

from nutriwise.estimator import estimate_meal
from nutriwise.storage import delete_meal, list_meals, save_meal

LOG_COLUMNS = ["ID", "Meal", "Calories", "Protein (g)", "Carbs (g)", "Fat (g)", "Source"]


def _today_view() -> tuple[list[list], str]:
    meals = list_meals(day=date.today())
    rows = [
        [meal.get("id"), meal.get("name"), meal.get("calories"), meal.get("protein"),
         meal.get("carbs"), meal.get("fat"), meal.get("source")]
        for meal in meals
    ]
    calories = sum(float(meal.get("calories", 0)) for meal in meals)
    summary = f"Today: {calories:.0f} kcal across {len(meals)} saved meal(s)."
    return rows, summary


def run_estimate(description: str):
    try:
        estimate = estimate_meal(description)
        return estimate, f"Estimate ready — {estimate['source']} ({estimate['confidence']} confidence)."
    except ValueError as error:
        raise gr.Error(str(error)) from error


def save_estimate(estimate: dict | None):
    if not estimate:
        raise gr.Error("Estimate a meal before saving it.")
    save_meal(estimate)
    rows, summary = _today_view()
    return rows, summary, "Meal saved to today's log."


def remove_meal(meal_id: str):
    if not (meal_id or "").strip():
        raise gr.Error("Enter the ID of the meal to delete.")
    if not delete_meal(meal_id.strip()):
        raise gr.Error("No saved meal was found with that ID.")
    rows, summary = _today_view()
    return rows, summary, "Meal removed."


def build_app() -> gr.Blocks:
    with gr.Blocks(title="NutriWise Calorie Tracker") as demo:
        gr.Markdown("# NutriWise Calorie Tracker\nDescribe a meal in everyday language to get an approximate nutrition estimate.")
        daily_summary = gr.Markdown()
        with gr.Row():
            description = gr.Textbox(
                label="Meal description",
                placeholder="For example: 2 idlis with a bowl of sambar",
                lines=2,
            )
        with gr.Row():
            estimate_button = gr.Button("Estimate", variant="primary")
            save_button = gr.Button("Save meal")
        status = gr.Markdown()
        estimate_output = gr.JSON(label="Latest estimate")
        gr.Markdown("### Today's saved meals")
        meal_table = gr.Dataframe(
            headers=LOG_COLUMNS,
            datatype=["str", "str", "number", "number", "number", "number", "str"],
            column_widths=["280px", "220px", "70px", "80px", "70px", "60px", "90px"],
            interactive=False,
        )
        with gr.Row():
            delete_id = gr.Textbox(label="Meal ID to delete", placeholder="Paste an ID from the table")
            delete_button = gr.Button("Delete meal", variant="stop")

        estimate_button.click(run_estimate, inputs=description, outputs=[estimate_output, status])
        save_button.click(save_estimate, inputs=estimate_output, outputs=[meal_table, daily_summary, status])
        delete_button.click(remove_meal, inputs=delete_id, outputs=[meal_table, daily_summary, status])
        demo.load(_today_view, outputs=[meal_table, daily_summary])
    return demo


def launch():
    """Build and launch the app for browser or notebook use."""
    return build_app().launch()


if __name__ == "__main__":
    launch()
