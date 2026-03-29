# AI Meal Planner API

Self-hosted API that generates personalized weekly meal plans based on calorie and macro targets, dietary restrictions, and meal frequency preferences. Built with FastAPI + SQLite — no external AI API required.

## Features

- **Meal Plan Generation** — Deterministic weekly plans built from 24 nutritionist-approved meals
- **Macro Targeting** — Set calories, protein, carbs, and fat goals per day
- **Dietary Filters** — Vegan, vegetarian, gluten-free, dairy-free, nut-free friendly
- **Shopping Lists** — Auto-generated aggregated shopping list per plan
- **Nutrition Lookup** — Search 1000s of foods via OpenFoodFacts API with local caching
- **SQLite Caching** — Reduces OpenFoodFacts API calls; cached entries valid 24h
- **Fully Self-Hosted** — No vendor lock-in, no AI API costs, no data leaving your server

## Tech Stack

- **Python 3.10+** / **FastAPI** — async API server
- **SQLite** — zero-config persistence and caching
- **httpx** — async HTTP client for OpenFoodFacts
- **Pydantic v2** — request/response validation

## Quick Start

### Option 1 — Pip

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Option 2 — Docker

```bash
docker build -t meal-planner-api .
docker run -p 8000:8000 meal-planner-api
```

### Option 3 — Docker Compose

```bash
docker compose up
```

## API Docs

Once running, open **http://localhost:8000/docs** for the interactive Swagger UI.

## Endpoints

### `POST /generate-meal-plan`

Generate a weekly meal plan.

```json
{
  "goals": {
    "calories": 2000,
    "protein_grams": 150,
    "carbs_grams": 200,
    "fat_grams": 65
  },
  "meals_per_day": 3,
  "days": 7,
  "dietary_restrictions": ["vegetarian"],
  "exclude_ingredients": []
}
```

**Response:**
```json
{
  "days": [
    {
      "day": 1,
      "meals": [
        {
          "name": "Oatmeal Power Bowl",
          "meal_type": "breakfast",
          "day": 1,
          "ingredients": [
            {"name": "oats", "amount_grams": 80, "calories": 311, ...}
          ],
          "total_calories": 610,
          "total_protein_grams": 40,
          "total_carbs_grams": 102,
          "total_fat_grams": 7
        }
      ],
      "totals": {"calories": 610, "protein_grams": 40, ...}
    }
  ],
  "shopping_list": [
    {"ingredient": "Oats", "total_grams": 560, "calories": 2177, ...}
  ],
  "nutrition_stats": {
    "total_calories": 14000,
    "total_protein_grams": 1050,
    "total_carbs_grams": 1400,
    "total_fat_grams": 455,
    "average_daily_calories": 2000
  },
  "goals": {...},
  "generated_at": "2026-03-29T07:30:00Z"
}
```

### `POST /nutrition-lookup`

Search for food nutrition data.

```json
{"query": "chicken breast", "limit": 5}
```

### `GET /health`

Returns API health status.

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_PATH` | `meal_planner.db` | SQLite database path |
| `OPENFOODFACTS_BASE` | `https://world.openfoodfacts.org/api/v2` | OpenFoodFacts API base URL |

## Food Database

The API ships with 40+ built-in foods covering proteins, carbs, fats, vegetables, fruits, and breakfast items. For anything else, it queries [OpenFoodFacts](https://world.openfoodfacts.org) (free, open API) and caches results in SQLite for 24 hours.

## Extending with AI

The current MVP uses deterministic meal scaling. To add LLM-powered recipe generation:

1. Add `langchain`, `langchain-openai` (or `ollama`) to `requirements.txt`
2. Create `app/ai_planner.py` with a LangChain chain that takes meal context + goals → recipe
3. Replace `_scale_meal` in `planner.py` with an AI call for custom recipe generation

## License

MIT License — see [LICENSE](LICENSE).
