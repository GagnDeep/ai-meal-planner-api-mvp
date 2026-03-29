"""Core meal planning logic — deterministic, no AI API required."""
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from app.models import (
    MealPlanRequest, MealPlanResponse, Meal, Ingredient, ShoppingItem,
    NutritionStats, NutritionGoals
)


# ── Meal templates ──────────────────────────────────────────────────────────────
BREAKFASTS = [
    {"name": "Oatmeal Power Bowl", "type": "breakfast", "ingredients": [
        {"name": "oats", "portion_g": 80, "cal": 311, "protein": 13.5, "carbs": 53, "fat": 5.5},
        {"name": "banana", "portion_g": 120, "cal": 107, "protein": 1.3, "carbs": 28, "fat": 0.4},
        {"name": "Greek yogurt", "portion_g": 150, "cal": 146, "protein": 25.5, "carbs": 9, "fat": 1.1},
        {"name": "honey", "portion_g": 15, "cal": 46, "protein": 0, "carbs": 12, "fat": 0},
    ]},
    {"name": "Egg & Avocado Toast", "type": "breakfast", "ingredients": [
        {"name": "bread", "portion_g": 60, "cal": 159, "protein": 5.4, "carbs": 29, "fat": 1.9},
        {"name": "eggs", "portion_g": 100, "cal": 155, "protein": 13, "carbs": 1.1, "fat": 11},
        {"name": "avocado", "portion_g": 75, "cal": 120, "protein": 1.5, "carbs": 6.8, "fat": 11.3},
    ]},
    {"name": "Protein Smoothie Bowl", "type": "breakfast", "ingredients": [
        {"name": "whey protein", "portion_g": 30, "cal": 120, "protein": 24, "carbs": 3, "fat": 1.5},
        {"name": "milk", "portion_g": 200, "cal": 84, "protein": 6.8, "carbs": 10, "fat": 2},
        {"name": "blueberries", "portion_g": 80, "cal": 46, "protein": 0.6, "carbs": 11, "fat": 0.2},
        {"name": "almonds", "portion_g": 20, "cal": 116, "protein": 4.2, "carbs": 4.4, "fat": 10},
    ]},
    {"name": "Greek Yogurt Parfait", "type": "breakfast", "ingredients": [
        {"name": "Greek yogurt", "portion_g": 200, "cal": 194, "protein": 34, "carbs": 12, "fat": 1.4},
        {"name": "granola", "portion_g": 40, "cal": 188, "protein": 4, "carbs": 26, "fat": 8},
        {"name": "strawberries", "portion_g": 80, "cal": 26, "protein": 0.6, "carbs": 6.2, "fat": 0.2},
        {"name": "honey", "portion_g": 10, "cal": 30, "protein": 0, "carbs": 8, "fat": 0},
    ]},
    {"name": "Veggie Scramble", "type": "breakfast", "ingredients": [
        {"name": "eggs", "portion_g": 150, "cal": 233, "protein": 19.5, "carbs": 1.7, "fat": 16.5},
        {"name": "spinach", "portion_g": 60, "cal": 14, "protein": 1.7, "carbs": 2.2, "fat": 0.2},
        {"name": "tomatoes", "portion_g": 80, "cal": 14, "protein": 0.7, "carbs": 3.1, "fat": 0.2},
        {"name": "cheese", "portion_g": 30, "cal": 121, "protein": 7.5, "carbs": 0.4, "fat": 10},
    ]},
    {"name": "Overnight Oats", "type": "breakfast", "ingredients": [
        {"name": "oats", "portion_g": 60, "cal": 233, "protein": 10, "carbs": 40, "fat": 4.1},
        {"name": "milk", "portion_g": 150, "cal": 63, "protein": 5.1, "carbs": 7.5, "fat": 1.5},
        {"name": " cottage cheese", "portion_g": 60, "cal": 59, "protein": 6.6, "carbs": 2, "fat": 2.6},
        {"name": "mango", "portion_g": 60, "cal": 36, "protein": 0.5, "carbs": 9, "fat": 0.2},
    ]},
]

LUNCHES = [
    {"name": "Grilled Chicken Salad", "type": "lunch", "ingredients": [
        {"name": "chicken breast", "portion_g": 150, "cal": 248, "protein": 46.5, "carbs": 0, "fat": 5.4},
        {"name": "lettuce", "portion_g": 80, "cal": 12, "protein": 1.1, "carbs": 2.3, "fat": 0.2},
        {"name": "tomatoes", "portion_g": 80, "cal": 14, "protein": 0.7, "carbs": 3.1, "fat": 0.2},
        {"name": "cucumber", "portion_g": 60, "cal": 9, "protein": 0.4, "carbs": 2.2, "fat": 0.1},
        {"name": "olive oil", "portion_g": 10, "cal": 88, "protein": 0, "carbs": 0, "fat": 10},
    ]},
    {"name": "Quinoa Buddha Bowl", "type": "lunch", "ingredients": [
        {"name": "quinoa", "portion_g": 120, "cal": 144, "protein": 5.3, "carbs": 25, "fat": 2.3},
        {"name": "chickpeas", "portion_g": 80, "cal": 120, "protein": 6, "carbs": 18, "fat": 2},
        {"name": "broccoli", "portion_g": 80, "cal": 27, "protein": 2.2, "carbs": 5.6, "fat": 0.3},
        {"name": "avocado", "portion_g": 50, "cal": 80, "protein": 1, "carbs": 4.5, "fat": 7.5},
        {"name": "hummus", "portion_g": 40, "cal": 66, "protein": 3.2, "carbs": 5.6, "fat": 3.8},
    ]},
    {"name": "Turkey & Rice Bowl", "type": "lunch", "ingredients": [
        {"name": "ground beef", "portion_g": 120, "cal": 300, "protein": 31, "carbs": 0, "fat": 18},
        {"name": "rice", "portion_g": 150, "cal": 195, "protein": 4.1, "carbs": 42, "fat": 0.5},
        {"name": "bell pepper", "portion_g": 80, "cal": 25, "protein": 0.8, "carbs": 4.8, "fat": 0.2},
        {"name": "onion", "portion_g": 50, "cal": 20, "protein": 0.6, "carbs": 4.7, "fat": 0.1},
    ]},
    {"name": "Lentil Soup with Bread", "type": "lunch", "ingredients": [
        {"name": "lentils", "portion_g": 100, "cal": 116, "protein": 9, "carbs": 20, "fat": 0.4},
        {"name": "soup", "portion_g": 300, "cal": 150, "protein": 6, "carbs": 24, "fat": 3},
        {"name": "bread", "portion_g": 60, "cal": 159, "protein": 5.4, "carbs": 29, "fat": 1.9},
    ]},
    {"name": "Black Bean Wrap", "type": "lunch", "ingredients": [
        {"name": "tortilla", "portion_g": 60, "cal": 187, "protein": 5, "carbs": 31, "fat": 5},
        {"name": "black beans", "portion_g": 100, "cal": 132, "protein": 8.9, "carbs": 24, "fat": 0.5},
        {"name": "rice", "portion_g": 80, "cal": 104, "protein": 2.2, "carbs": 22, "fat": 0.2},
        {"name": "tomatoes", "portion_g": 60, "cal": 11, "protein": 0.5, "carbs": 2.3, "fat": 0.1},
        {"name": "cheese", "portion_g": 25, "cal": 101, "protein": 6.3, "carbs": 0.3, "fat": 8.3},
    ]},
    {"name": "Salmon Poke Bowl", "type": "lunch", "ingredients": [
        {"name": "salmon", "portion_g": 140, "cal": 291, "protein": 28, "carbs": 0, "fat": 18.2},
        {"name": "rice", "portion_g": 120, "cal": 156, "protein": 3.2, "carbs": 34, "fat": 0.4},
        {"name": "avocado", "portion_g": 50, "cal": 80, "protein": 1, "carbs": 4.5, "fat": 7.5},
        {"name": "cucumber", "portion_g": 50, "cal": 8, "protein": 0.4, "carbs": 1.8, "fat": 0.1},
    ]},
]

DINNERS = [
    {"name": "Grilled Chicken with Sweet Potato", "type": "dinner", "ingredients": [
        {"name": "chicken breast", "portion_g": 180, "cal": 297, "protein": 55.8, "carbs": 0, "fat": 6.5},
        {"name": "sweet potato", "portion_g": 200, "cal": 172, "protein": 3.2, "carbs": 40, "fat": 0.2},
        {"name": "broccoli", "portion_g": 100, "cal": 34, "protein": 2.8, "carbs": 7, "fat": 0.4},
        {"name": "olive oil", "portion_g": 8, "cal": 71, "protein": 0, "carbs": 0, "fat": 8},
    ]},
    {"name": "Beef Stir Fry", "type": "dinner", "ingredients": [
        {"name": "ground beef", "portion_g": 150, "cal": 375, "protein": 39, "carbs": 0, "fat": 22.5},
        {"name": "rice", "portion_g": 150, "cal": 195, "protein": 4.1, "carbs": 42, "fat": 0.5},
        {"name": "bell pepper", "portion_g": 80, "cal": 25, "protein": 0.8, "carbs": 4.8, "fat": 0.2},
        {"name": "onion", "portion_g": 60, "cal": 24, "protein": 0.7, "carbs": 5.6, "fat": 0.1},
        {"name": "mushrooms", "portion_g": 60, "cal": 13, "protein": 1.9, "carbs": 2, "fat": 0.2},
    ]},
    {"name": "Baked Salmon with Quinoa", "type": "dinner", "ingredients": [
        {"name": "salmon", "portion_g": 180, "cal": 374, "protein": 36, "carbs": 0, "fat": 23.4},
        {"name": "quinoa", "portion_g": 120, "cal": 144, "protein": 5.3, "carbs": 25, "fat": 2.3},
        {"name": "zucchini", "portion_g": 120, "cal": 20, "protein": 1.4, "carbs": 3.7, "fat": 0.4},
        {"name": "olive oil", "portion_g": 10, "cal": 88, "protein": 0, "carbs": 0, "fat": 10},
    ]},
    {"name": "Tofu Veggie Stir Fry", "type": "dinner", "ingredients": [
        {"name": "tofu", "portion_g": 150, "cal": 114, "protein": 12, "carbs": 2.9, "fat": 7.2},
        {"name": "broccoli", "portion_g": 100, "cal": 34, "protein": 2.8, "carbs": 7, "fat": 0.4},
        {"name": "bell pepper", "portion_g": 80, "cal": 25, "protein": 0.8, "carbs": 4.8, "fat": 0.2},
        {"name": "rice", "portion_g": 120, "cal": 156, "protein": 3.2, "carbs": 34, "fat": 0.4},
    ]},
    {"name": "Pasta with Meat Sauce", "type": "dinner", "ingredients": [
        {"name": "pasta", "portion_g": 120, "cal": 157, "protein": 6, "carbs": 30, "fat": 1.3},
        {"name": "ground beef", "portion_g": 100, "cal": 250, "protein": 26, "carbs": 0, "fat": 15},
        {"name": "tomatoes", "portion_g": 100, "cal": 18, "protein": 0.9, "carbs": 3.9, "fat": 0.2},
        {"name": "onion", "portion_g": 50, "cal": 20, "protein": 0.6, "carbs": 4.7, "fat": 0.1},
    ]},
    {"name": "Tuna Salad Nicoise", "type": "dinner", "ingredients": [
        {"name": "tuna", "portion_g": 140, "cal": 185, "protein": 39, "carbs": 0, "fat": 1.4},
        {"name": "lettuce", "portion_g": 80, "cal": 12, "protein": 1.1, "carbs": 2.3, "fat": 0.2},
        {"name": "potato", "portion_g": 100, "cal": 77, "protein": 2, "carbs": 17, "fat": 0.1},
        {"name": "eggs", "portion_g": 50, "cal": 78, "protein": 6.5, "carbs": 0.6, "fat": 5.5},
        {"name": "olive oil", "portion_g": 10, "cal": 88, "protein": 0, "carbs": 0, "fat": 10},
    ]},
]

SNACKS = [
    {"name": "Protein Shake", "type": "snack", "ingredients": [
        {"name": "whey protein", "portion_g": 30, "cal": 120, "protein": 24, "carbs": 3, "fat": 1.5},
        {"name": "milk", "portion_g": 250, "cal": 105, "protein": 8.5, "carbs": 12.5, "fat": 2.5},
    ]},
    {"name": "Apple with Almond Butter", "type": "snack", "ingredients": [
        {"name": "apple", "portion_g": 180, "cal": 94, "protein": 0.5, "carbs": 25, "fat": 0.4},
        {"name": "peanut butter", "portion_g": 30, "cal": 176, "protein": 7.5, "carbs": 6, "fat": 15},
    ]},
    {"name": "Cottage Cheese & Fruit", "type": "snack", "ingredients": [
        {"name": "cottage cheese", "portion_g": 150, "cal": 147, "protein": 16.5, "carbs": 5.1, "fat": 6.5},
        {"name": "blueberries", "portion_g": 60, "cal": 34, "protein": 0.4, "carbs": 8.4, "fat": 0.2},
    ]},
    {"name": "Hummus & Veggies", "type": "snack", "ingredients": [
        {"name": "hummus", "portion_g": 80, "cal": 133, "protein": 6.3, "carbs": 11.2, "fat": 7.7},
        {"name": "carrots", "portion_g": 80, "cal": 33, "protein": 0.7, "carbs": 8, "fat": 0.2},
        {"name": "cucumber", "portion_g": 60, "cal": 9, "protein": 0.4, "carbs": 2.2, "fat": 0.1},
    ]},
    {"name": "Trail Mix", "type": "snack", "ingredients": [
        {"name": "almonds", "portion_g": 30, "cal": 174, "protein": 6, "carbs": 6.6, "fat": 15},
    ]},
]

MEAL_POOLS = {
    "breakfast": BREAKFASTS,
    "lunch": LUNCHES,
    "dinner": DINNERS,
    "snack": SNACKS,
}


def _scale_meal(meal: dict, target_calories: float) -> dict:
    """Scale a meal's portions to hit target calories while keeping ratios."""
    current_cal = sum(i["cal"] * i["portion_g"] / 100 for i in meal["ingredients"])
    if current_cal <= 0:
        return meal
    factor = target_calories / current_cal
    scaled = []
    for ing in meal["ingredients"]:
        new_g = round(ing["portion_g"] * factor, 1)
        scaled.append({
            "name": ing["name"],
            "amount_grams": new_g,
            "calories": round(ing["cal"] * new_g / 100, 1),
            "protein_grams": round(ing["protein"] * new_g / 100, 1),
            "carbs_grams": round(ing["carbs"] * new_g / 100, 1),
            "fat_grams": round(ing["fat"] * new_g / 100, 1),
        })
    total_c = sum(s["calories"] for s in scaled)
    total_p = sum(s["protein_grams"] for s in scaled)
    total_carb = sum(s["carbs_grams"] for s in scaled)
    total_f = sum(s["fat_grams"] for s in scaled)
    return {
        "name": meal["name"],
        "meal_type": meal["type"],
        "ingredients": scaled,
        "total_calories": round(total_c, 1),
        "total_protein_grams": round(total_p, 1),
        "total_carbs_grams": round(total_carb, 1),
        "total_fat_grams": round(total_f, 1),
    }


def _best_meal(pool: list, target_cal: float, used_names: set) -> tuple[dict, int]:
    """Pick the meal closest to target_cal that hasn't been used this week."""
    best = None
    best_score = float("inf")
    best_idx = 0
    for i, m in enumerate(pool):
        cal = sum(x["cal"] * x["portion_g"] / 100 for x in m["ingredients"])
        score = abs(cal - target_cal)
        name_key = m["name"].lower()
        if name_key in used_names:
            score += 200  # penalize repeats
        if score < best_score:
            best_score = score
            best = m
            best_idx = i
    return best, best_idx


def generate_meal_plan(req: MealPlanRequest) -> MealPlanResponse:
    """Generate a weekly meal plan that meets nutritional goals."""
    random.seed(req.goals.calories)  # Deterministic per request

    meal_types = []
    if req.meals_per_day >= 3:
        meal_types = ["breakfast", "lunch", "dinner"]
    if req.meals_per_day >= 4:
        meal_types.append("snack")
    if req.meals_per_day == 2:
        meal_types = ["breakfast", "dinner"]
    if req.meals_per_day == 5 or req.meals_per_day == 6:
        meal_types = ["breakfast", "snack", "lunch", "snack", "dinner"][:req.meals_per_day]

    # Daily calorie distribution: 25% breakfast, 35% lunch, 30% dinner, 10% snacks
    cal_distribution = {
        1: [1.0],
        2: [0.45, 0.55],
        3: [0.25, 0.35, 0.40],
        4: [0.25, 0.10, 0.35, 0.30],
        5: [0.20, 0.08, 0.30, 0.12, 0.30],
        6: [0.18, 0.07, 0.28, 0.07, 0.25, 0.15],
    }
    dist = cal_distribution.get(req.meals_per_day, cal_distribution[3])

    all_meals: list[Meal] = []
    used_names: dict[str, set[str]] = {k: set() for k in MEAL_POOLS}

    for day in range(1, req.days + 1):
        day_meals = []
        daily_cal = req.goals.calories

        for meal_idx, meal_type in enumerate(meal_types):
            target_cal = daily_cal * dist[meal_idx]
            pool = MEAL_POOLS.get(meal_type, [])
            if not pool:
                continue
            raw, _ = _best_meal(pool, target_cal, used_names[meal_type])
            scaled = _scale_meal(raw, target_cal)
            scaled["day"] = day
            meal_obj = Meal(
                name=scaled["name"],
                meal_type=scaled["meal_type"],
                day=scaled["day"],
                ingredients=[Ingredient(**i) for i in scaled["ingredients"]],
                total_calories=scaled["total_calories"],
                total_protein_grams=scaled["total_protein_grams"],
                total_carbs_grams=scaled["total_carbs_grams"],
                total_fat_grams=scaled["total_fat_grams"],
            )
            day_meals.append(meal_obj)
            used_names[meal_type].add(raw["name"].lower())
            daily_cal -= scaled["total_calories"]

        all_meals.extend(day_meals)

    # Build shopping list
    ingredient_totals: dict[str, dict] = {}
    for meal in all_meals:
        for ing in meal.ingredients:
            key = ing.name.lower()
            if key not in ingredient_totals:
                ingredient_totals[key] = {"grams": 0, "cal": 0, "protein": 0, "carbs": 0, "fat": 0}
            ingredient_totals[key]["grams"] += ing.amount_grams
            ingredient_totals[key]["cal"] += ing.calories
            ingredient_totals[key]["protein"] += ing.protein_grams
            ingredient_totals[key]["carbs"] += ing.carbs_grams
            ingredient_totals[key]["fat"] += ing.fat_grams

    shopping = [
        ShoppingItem(
            ingredient=k.title(),
            total_grams=round(v["grams"], 1),
            calories=round(v["cal"], 1),
            protein_grams=round(v["protein"], 1),
            carbs_grams=round(v["carbs"], 1),
            fat_grams=round(v["fat"], 1),
        )
        for k, v in ingredient_totals.items()
    ]
    shopping.sort(key=lambda x: x.ingredient)

    # Nutrition stats
    total_cal = sum(m.total_calories for m in all_meals)
    total_prot = sum(m.total_protein_grams for m in all_meals)
    total_carb = sum(m.total_carbs_grams for m in all_meals)
    total_fat = sum(m.total_fat_grams for m in all_meals)

    days_data = []
    for day in range(1, req.days + 1):
        day_meals = [m for m in all_meals if m.day == day]
        days_data.append({
            "day": day,
            "meals": [m.model_dump() for m in day_meals],
            "totals": {
                "calories": round(sum(m.total_calories for m in day_meals), 1),
                "protein_grams": round(sum(m.total_protein_grams for m in day_meals), 1),
                "carbs_grams": round(sum(m.total_carbs_grams for m in day_meals), 1),
                "fat_grams": round(sum(m.total_fat_grams for m in day_meals), 1),
            },
        })

    return MealPlanResponse(
        days=days_data,
        shopping_list=shopping,
        nutrition_stats=NutritionStats(
            total_calories=round(total_cal, 1),
            total_protein_grams=round(total_prot, 1),
            total_carbs_grams=round(total_carb, 1),
            total_fat_grams=round(total_fat, 1),
            average_daily_calories=round(total_cal / req.days, 1),
        ),
        goals=req.goals,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
