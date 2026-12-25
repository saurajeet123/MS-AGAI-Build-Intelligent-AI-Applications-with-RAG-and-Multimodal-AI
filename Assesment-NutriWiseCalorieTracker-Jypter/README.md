# NutriWise Calorie Tracker

NutriWise is a local Gradio application that estimates meal calories and macronutrients from a natural-language description. It uses a small local prepared-food reference first, optional nutrition services for unrecognized meals, and OpenAI as its only LLM fallback. Every estimate includes a source, confidence label, and uncertainty note. Estimates are informational and are not medical advice.

## Requirements

- Python 3.10+
- Optional API keys: OpenAI, API Ninjas, or USDA FoodData Central

## Setup

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add any provider keys to `.env`. The application remains usable without keys: common foods use local estimates, while unknown meals receive an explicitly labeled rough fallback.

## Run

Open [NutriWiseCalorieTracker.ipynb](NutriWiseCalorieTracker.ipynb) in Jupyter or VS Code, run the setup and source cells, and run the final launch cell. Open the local URL printed by Gradio.

## Architecture

All application source is contained in `NutriWiseCalorieTracker.ipynb`:

- Local prepared-food reference and portion parser.
- Optional API Ninjas, USDA, Open Food Facts, and OpenAI adapters.
- Fallback ordering, validation, and rough fallback behavior.
- Pydantic output model.
- Atomic JSON persistence in `data/meals.json`.
- Gradio interface.

Configure optional nutrition services with `API_NINJAS_KEY` or `USDA_API_KEY`. OpenAI is the only LLM provider; configure `OPENAI_API_KEY` and optionally set `OPENAI_MODEL`, `OPENAI_BASE_URL`, or `OPENAI_CHAT_COMPLETIONS_URL`. The chat-completions URL takes precedence over the base URL; if neither endpoint is set, the app uses `https://api.openai.com/v1/chat/completions`. After nutrition lookups return no result or fail, the app tries OpenAI once and then uses the rough fallback if OpenAI is unavailable or unconfigured. OpenAI network errors are logged and do not stop the estimate workflow.

The meal log stores UUID, local ISO date, timezone-aware `created_at`, and all normalized estimate fields. The log file is created on first save and is excluded from version control.

## Tests

The standalone test module has been replaced by notebook source. Run local parser, estimator, provider, and storage checks interactively in the notebook; provider tests should use mocked HTTP responses and do not require API credentials or network access.

## Submission notes

The app and report are included in this project folder. To share the complete source, report, and any screenshots, upload this folder to Google Drive and create a share link using your account. This workspace has no Google Drive publishing connection, so a share link cannot be generated here. Capture screenshots after launching the app with your desired demo inputs.
