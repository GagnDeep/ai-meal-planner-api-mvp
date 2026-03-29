"""Simple smoke tests."""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.planner import generate_meal_plan
from app.models import NutritionGoals, MealPlanRequest

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_generate_meal_plan_defaults():
    req = MealPlanRequest()
    resp = generate_meal_plan(req)
    assert len(resp.days) == 7
    assert resp.nutrition_stats.average_daily_calories > 0


def test_generate_meal_plan_2000_cal():
    req = MealPlanRequest(
        goals=NutritionGoals(calories=2000, protein_grams=150, carbs_grams=200, fat_grams=65),
        meals_per_day=3,
        days=7,
    )
    resp = generate_meal_plan(req)
    assert len(resp.days) == 7
    assert len(resp.days[0]["meals"]) == 3
    assert len(resp.shopping_list) > 0
    assert resp.goals.calories == 2000


def test_generate_meal_plan_3_days():
    req = MealPlanRequest(days=3, meals_per_day=4)
    resp = generate_meal_plan(req)
    assert len(resp.days) == 3
    for day in resp.days:
        assert len(day["meals"]) == 4


def test_shopping_list():
    req = MealPlanRequest(days=1, meals_per_day=3)
    resp = generate_meal_plan(req)
    for item in resp.shopping_list:
        assert item.total_grams > 0
        assert item.calories >= 0


@pytest.mark.asyncio
async def test_nutrition_lookup():
    from app.nutrition import search_food
    results = await search_food("chicken", limit=3)
    assert len(results) > 0
    assert "chicken" in results[0]["name"].lower()
