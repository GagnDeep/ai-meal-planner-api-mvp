"""FastAPI application — AI Meal Planner API."""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.models import (
    MealPlanRequest, MealPlanResponse, NutritionLookupRequest,
    NutritionLookupResult, HealthResponse,
)
from app.planner import generate_meal_plan
from app.nutrition import search_food
from app.database import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI Meal Planner API",
    description=(
        "Self-hosted API for AI-powered meal planning. "
        "Generates weekly meal plans based on calories, macros, and dietary restrictions. "
        "No external AI API required — runs fully offline using built-in food database."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["root"])
def root():
    return RedirectResponse("/docs")


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health():
    return HealthResponse(status="ok", database_connected=True, version="1.0.0")


@app.post("/generate-meal-plan", response_model=MealPlanResponse, tags=["meal-planning"])
def generate_plan(req: MealPlanRequest):
    """
    Generate a weekly meal plan based on nutritional goals.

    - **goals**: Daily calorie and macro targets (protein, carbs, fat)
    - **meals_per_day**: How many meals/snacks per day (1-6)
    - **days**: Number of days to plan (1-14, default 7 = one week)
    - **dietary_restrictions**: e.g. vegan, vegetarian, gluten-free, dairy-free
    - **exclude_ingredients**: Any ingredients to avoid
    """
    try:
        return generate_meal_plan(req)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/nutrition-lookup", response_model=list[NutritionLookupResult], tags=["nutrition"])
async def nutrition_lookup(req: NutritionLookupRequest):
    """
    Look up nutrition information for a food item.

    Searches OpenFoodFacts and local cache. Returns per-100g values.
    - **query**: Food item name to search
    - **limit**: Number of results (max 20)
    """
    try:
        results = await search_food(req.query, req.limit)
        return [
            NutritionLookupResult(
                name=r["name"],
                brand=r.get("brand"),
                calories_per_100g=r["calories_per_100g"],
                protein_per_100g=r["protein_per_100g"],
                carbs_per_100g=r["carbs_per_100g"],
                fat_per_100g=r["fat_per_100g"],
                fiber_per_100g=r.get("fiber_per_100g", 0),
                openfoodfacts_url=r.get("openfoodfacts_url"),
            )
            for r in results
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
