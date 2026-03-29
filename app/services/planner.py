import json
from collections import defaultdict

import httpx

from app.config import get_settings
from app.schemas import (
    DailyMealPlan,
    Ingredient,
    MacroTargets,
    MealPlanRequest,
    MealPlanResponse,
    PlannedMeal,
    Recipe,
    ShoppingListItem,
    NutritionSummary,
)


MEAL_TYPE_SEQUENCE = ["breakfast", "lunch", "dinner", "snack"]

BASE_RECIPES = [
    {
        "name": "Tofu Scramble Bowl",
        "meal_type": "breakfast",
        "tags": {"vegan", "vegetarian", "gluten-free"},
        "nutrition": {"calories": 420, "protein": 28, "fat": 18, "carbs": 32},
        "ingredients": [
            {"name": "firm tofu", "quantity": 180, "unit": "g"},
            {"name": "spinach", "quantity": 60, "unit": "g"},
            {"name": "bell pepper", "quantity": 80, "unit": "g"},
            {"name": "olive oil", "quantity": 1, "unit": "tbsp"},
            {"name": "rolled oats", "quantity": 50, "unit": "g"},
        ],
        "steps": [
            "Crumble tofu and saute with olive oil, spinach, and bell pepper.",
            "Season with salt, pepper, and turmeric.",
            "Serve warm with cooked oats on the side.",
        ],
        "description": "High-protein plant-based breakfast with moderate carbs.",
    },
    {
        "name": "Greek Yogurt Berry Bowl",
        "meal_type": "breakfast",
        "tags": {"vegetarian", "high-protein"},
        "nutrition": {"calories": 390, "protein": 32, "fat": 10, "carbs": 42},
        "ingredients": [
            {"name": "greek yogurt", "quantity": 250, "unit": "g"},
            {"name": "berries", "quantity": 120, "unit": "g"},
            {"name": "chia seeds", "quantity": 15, "unit": "g"},
            {"name": "almonds", "quantity": 20, "unit": "g"},
            {"name": "honey", "quantity": 1, "unit": "tbsp"},
        ],
        "steps": [
            "Add yogurt to a bowl and top with berries, chia seeds, and almonds.",
            "Drizzle honey over the bowl.",
        ],
        "description": "Quick breakfast with dense protein and fiber.",
    },
    {
        "name": "Chicken Quinoa Power Salad",
        "meal_type": "lunch",
        "tags": {"gluten-free", "high-protein"},
        "nutrition": {"calories": 560, "protein": 48, "fat": 18, "carbs": 46},
        "ingredients": [
            {"name": "chicken breast", "quantity": 180, "unit": "g"},
            {"name": "cooked quinoa", "quantity": 160, "unit": "g"},
            {"name": "mixed greens", "quantity": 80, "unit": "g"},
            {"name": "cucumber", "quantity": 100, "unit": "g"},
            {"name": "olive oil", "quantity": 1, "unit": "tbsp"},
        ],
        "steps": [
            "Season and grill the chicken breast until cooked through.",
            "Combine quinoa, greens, and cucumber in a bowl.",
            "Slice chicken and serve over the salad with olive oil.",
        ],
        "description": "Lean-protein lunch with balanced carbs and fats.",
    },
    {
        "name": "Lentil Chickpea Salad",
        "meal_type": "lunch",
        "tags": {"vegan", "vegetarian", "gluten-free"},
        "nutrition": {"calories": 520, "protein": 24, "fat": 16, "carbs": 68},
        "ingredients": [
            {"name": "cooked lentils", "quantity": 180, "unit": "g"},
            {"name": "chickpeas", "quantity": 140, "unit": "g"},
            {"name": "tomatoes", "quantity": 100, "unit": "g"},
            {"name": "cucumber", "quantity": 100, "unit": "g"},
            {"name": "olive oil", "quantity": 1, "unit": "tbsp"},
        ],
        "steps": [
            "Mix lentils, chickpeas, tomatoes, and cucumber.",
            "Dress with olive oil, lemon juice, salt, and pepper.",
        ],
        "description": "Fiber-forward vegan lunch with pantry-friendly ingredients.",
    },
    {
        "name": "Salmon Rice Plate",
        "meal_type": "dinner",
        "tags": {"gluten-free", "high-protein"},
        "nutrition": {"calories": 670, "protein": 45, "fat": 28, "carbs": 54},
        "ingredients": [
            {"name": "salmon fillet", "quantity": 180, "unit": "g"},
            {"name": "cooked rice", "quantity": 180, "unit": "g"},
            {"name": "broccoli", "quantity": 120, "unit": "g"},
            {"name": "olive oil", "quantity": 1, "unit": "tbsp"},
            {"name": "lemon", "quantity": 0.5, "unit": "piece"},
        ],
        "steps": [
            "Bake or pan-sear the salmon until flaky.",
            "Steam broccoli and serve with rice.",
            "Finish with olive oil and lemon juice.",
        ],
        "description": "Omega-3 rich dinner with steady carbs.",
    },
    {
        "name": "Tempeh Peanut Stir-Fry",
        "meal_type": "dinner",
        "tags": {"vegan", "vegetarian"},
        "nutrition": {"calories": 640, "protein": 34, "fat": 24, "carbs": 66},
        "ingredients": [
            {"name": "tempeh", "quantity": 180, "unit": "g"},
            {"name": "brown rice", "quantity": 180, "unit": "g"},
            {"name": "broccoli", "quantity": 100, "unit": "g"},
            {"name": "carrots", "quantity": 80, "unit": "g"},
            {"name": "peanut butter", "quantity": 1, "unit": "tbsp"},
        ],
        "steps": [
            "Pan-sear tempeh until browned.",
            "Stir-fry vegetables until tender-crisp.",
            "Whisk peanut butter with warm water and soy-free seasoning, then toss with rice and tempeh.",
        ],
        "description": "Satisfying vegan dinner with strong protein density.",
    },
    {
        "name": "Protein Snack Box",
        "meal_type": "snack",
        "tags": {"gluten-free", "vegetarian"},
        "nutrition": {"calories": 280, "protein": 20, "fat": 14, "carbs": 18},
        "ingredients": [
            {"name": "cottage cheese", "quantity": 180, "unit": "g"},
            {"name": "apple", "quantity": 1, "unit": "piece"},
            {"name": "walnuts", "quantity": 15, "unit": "g"},
        ],
        "steps": [
            "Portion the cottage cheese, sliced apple, and walnuts into a snack box.",
        ],
        "description": "Portable snack with protein and healthy fats.",
    },
    {
        "name": "Hummus Veggie Plate",
        "meal_type": "snack",
        "tags": {"vegan", "vegetarian", "gluten-free"},
        "nutrition": {"calories": 250, "protein": 9, "fat": 12, "carbs": 28},
        "ingredients": [
            {"name": "hummus", "quantity": 80, "unit": "g"},
            {"name": "carrot sticks", "quantity": 100, "unit": "g"},
            {"name": "cucumber", "quantity": 100, "unit": "g"},
            {"name": "rice cakes", "quantity": 2, "unit": "piece"},
        ],
        "steps": [
            "Serve hummus with vegetables and rice cakes.",
        ],
        "description": "Simple plant-based snack that fills calorie gaps cleanly.",
    },
]


class MealPlannerService:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def generate(self, request: MealPlanRequest) -> MealPlanResponse:
        daily_target = NutritionSummary(
            calories=float(request.calories),
            protein=float(request.macros.protein),
            fat=float(request.macros.fat),
            carbs=float(request.macros.carbs),
        )
        recipe_pool = self._filter_recipes(BASE_RECIPES, request.dietary_restrictions)
        if self.settings.use_ollama:
            ai_recipes = await self._generate_ai_recipes(request)
            merged_pool = self._merge_recipe_pools(recipe_pool, ai_recipes)
            recipe_pool = self._filter_recipes(merged_pool, request.dietary_restrictions)

        days: list[DailyMealPlan] = []
        for day_index in range(request.days):
            meals = self._build_day_plan(
                recipe_pool=recipe_pool,
                meal_count_per_day=request.meal_count_per_day,
                daily_target=daily_target,
                offset=day_index,
            )
            days.append(
                DailyMealPlan(
                    day=day_index + 1,
                    nutrition_target=daily_target,
                    meals=meals,
                )
            )

        return MealPlanResponse(
            request=request,
            days=days,
            shopping_list=self._build_shopping_list(days),
        )

    def _filter_recipes(self, recipes: list[dict], restrictions: list[str]) -> list[dict]:
        if not restrictions:
            return recipes.copy()
        required_tags = set(restrictions)
        filtered = [recipe for recipe in recipes if required_tags.issubset(set(recipe["tags"]))]
        return filtered or recipes.copy()

    async def _generate_ai_recipes(self, request: MealPlanRequest) -> list[dict]:
        prompt = {
            "dietary_restrictions": request.dietary_restrictions,
            "meal_count_per_day": request.meal_count_per_day,
            "daily_macros": request.macros.model_dump(),
            "daily_calories": request.calories,
            "instructions": "Return a JSON array of 4 recipe objects matching the same schema as the built-in recipes.",
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.settings.ollama_base_url}/api/generate",
                    json={
                        "model": self.settings.ollama_model,
                        "prompt": json.dumps(prompt),
                        "stream": False,
                        "format": "json",
                    },
                )
                response.raise_for_status()
            content = response.json().get("response", "[]")
            parsed = json.loads(content)
            return [recipe for recipe in parsed if isinstance(recipe, dict)]
        except Exception:
            return []

    def _merge_recipe_pools(self, base: list[dict], ai_recipes: list[dict]) -> list[dict]:
        valid_ai_recipes = []
        for recipe in ai_recipes:
            if {"name", "meal_type", "tags", "nutrition", "ingredients", "steps", "description"}.issubset(recipe):
                valid_ai_recipes.append(recipe)
        return base + valid_ai_recipes

    def _build_day_plan(
        self,
        recipe_pool: list[dict],
        meal_count_per_day: int,
        daily_target: NutritionSummary,
        offset: int,
    ) -> list[PlannedMeal]:
        selected_meal_types = MEAL_TYPE_SEQUENCE[:meal_count_per_day]
        meal_targets = self._meal_macro_targets(daily_target, meal_count_per_day)
        meals: list[PlannedMeal] = []

        for idx, meal_type in enumerate(selected_meal_types):
            candidates = [recipe for recipe in recipe_pool if recipe["meal_type"] == meal_type]
            if not candidates:
                candidates = recipe_pool
            recipe = candidates[(offset + idx) % len(candidates)]
            scaled_recipe = self._scale_recipe(recipe, meal_targets[idx])
            meals.append(
                PlannedMeal(
                    meal_name=scaled_recipe["name"],
                    meal_type=meal_type,
                    recipe=Recipe(
                        name=scaled_recipe["name"],
                        description=scaled_recipe["description"],
                        ingredients=[Ingredient(**item) for item in scaled_recipe["ingredients"]],
                        steps=scaled_recipe["steps"],
                        nutrition=NutritionSummary(**scaled_recipe["nutrition"]),
                    ),
                )
            )
        return meals

    def _meal_macro_targets(
        self, daily_target: NutritionSummary, meal_count_per_day: int
    ) -> list[MacroTargets]:
        calorie_shares = {
            1: [1.0],
            2: [0.45, 0.55],
            3: [0.3, 0.35, 0.35],
            4: [0.25, 0.3, 0.3, 0.15],
        }.get(meal_count_per_day)
        if not calorie_shares:
            equal_share = round(1 / meal_count_per_day, 4)
            calorie_shares = [equal_share for _ in range(meal_count_per_day)]

        targets = []
        for share in calorie_shares:
            targets.append(
                MacroTargets(
                    protein=daily_target.protein * share,
                    fat=daily_target.fat * share,
                    carbs=daily_target.carbs * share,
                )
            )
        return targets

    def _scale_recipe(self, recipe: dict, target: MacroTargets) -> dict:
        recipe_macros = recipe["nutrition"]
        scale_candidates = []
        if recipe_macros["protein"] > 0:
            scale_candidates.append(target.protein / recipe_macros["protein"])
        if recipe_macros["fat"] > 0:
            scale_candidates.append(target.fat / recipe_macros["fat"])
        if recipe_macros["carbs"] > 0:
            scale_candidates.append(target.carbs / recipe_macros["carbs"])
        scale = min(max(sum(scale_candidates) / len(scale_candidates), 0.75), 1.5) if scale_candidates else 1.0

        scaled = {
            "name": recipe["name"],
            "description": recipe["description"],
            "steps": recipe["steps"],
            "ingredients": [],
            "nutrition": {},
        }
        for ingredient in recipe["ingredients"]:
            scaled["ingredients"].append(
                {
                    "name": ingredient["name"],
                    "quantity": round(float(ingredient["quantity"]) * scale, 2),
                    "unit": ingredient["unit"],
                }
            )
        for key, value in recipe["nutrition"].items():
            scaled["nutrition"][key] = round(float(value) * scale, 2)
        return scaled

    def _build_shopping_list(self, days: list[DailyMealPlan]) -> list[ShoppingListItem]:
        aggregate: dict[tuple[str, str], float] = defaultdict(float)
        for day in days:
            for meal in day.meals:
                for ingredient in meal.recipe.ingredients:
                    aggregate[(ingredient.name, ingredient.unit)] += ingredient.quantity

        return [
            ShoppingListItem(
                ingredient=name,
                total_quantity=round(quantity, 2),
                unit=unit,
            )
            for (name, unit), quantity in sorted(aggregate.items())
        ]
