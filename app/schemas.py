from typing import Literal

from pydantic import BaseModel, Field, field_validator


class MacroTargets(BaseModel):
    protein: float = Field(..., ge=0)
    fat: float = Field(..., ge=0)
    carbs: float = Field(..., ge=0)


class MealPlanRequest(BaseModel):
    calories: int = Field(..., gt=0, le=10000)
    macros: MacroTargets
    dietary_restrictions: list[str] = Field(default_factory=list)
    meal_count_per_day: int = Field(default=3, ge=1, le=8)
    days: int = Field(default=7, ge=1, le=14)

    @field_validator("dietary_restrictions")
    @classmethod
    def normalize_restrictions(cls, values: list[str]) -> list[str]:
        return sorted({value.strip().lower() for value in values if value.strip()})


class NutritionLookupRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=100)


class Ingredient(BaseModel):
    name: str
    quantity: float = Field(..., gt=0)
    unit: str


class NutritionSummary(BaseModel):
    calories: float
    protein: float
    fat: float
    carbs: float


class Recipe(BaseModel):
    name: str
    description: str
    ingredients: list[Ingredient]
    steps: list[str]
    nutrition: NutritionSummary


class PlannedMeal(BaseModel):
    meal_name: str
    meal_type: Literal["breakfast", "lunch", "dinner", "snack"]
    recipe: Recipe


class DailyMealPlan(BaseModel):
    day: int
    nutrition_target: NutritionSummary
    meals: list[PlannedMeal]


class ShoppingListItem(BaseModel):
    ingredient: str
    total_quantity: float
    unit: str


class MealPlanResponse(BaseModel):
    request: MealPlanRequest
    days: list[DailyMealPlan]
    shopping_list: list[ShoppingListItem]


class FoodProduct(BaseModel):
    name: str
    brand: str | None = None
    serving_size: str | None = None
    nutrition_per_100g: NutritionSummary
    source: str = "openfoodfacts"
    cached: bool = False


class NutritionLookupResponse(BaseModel):
    query: str
    results: list[FoodProduct]
