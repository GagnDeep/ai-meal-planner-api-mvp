"""Pydantic models for the Meal Planner API."""
from __future__ import annotations
from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


class NutritionGoals(BaseModel):
    calories: int = Field(default=2000, ge=500, le=10000, description="Daily calorie target")
    protein_grams: int = Field(default=150, ge=0, le=1000, description="Daily protein target in grams")
    carbs_grams: int = Field(default=200, ge=0, le=2000, description="Daily carbohydrate target in grams")
    fat_grams: int = Field(default=65, ge=0, le=500, description="Daily fat target in grams")


class MealPlanRequest(BaseModel):
    goals: NutritionGoals = Field(default_factory=NutritionGoals)
    meals_per_day: int = Field(default=3, ge=1, le=6, description="Number of meals per day")
    days: int = Field(default=7, ge=1, le=14, description="Number of days to plan")
    dietary_restrictions: list[str] = Field(
        default_factory=list,
        description="e.g. vegan, vegetarian, gluten-free, dairy-free, nut-free"
    )
    exclude_ingredients: list[str] = Field(default_factory=list, description="Ingredients to exclude")
    language: str = Field(default="en", description="Language code for meal names (en, es, fr, de)")


class Ingredient(BaseModel):
    name: str
    amount_grams: float
    calories: float
    protein_grams: float
    carbs_grams: float
    fat_grams: float


class Meal(BaseModel):
    name: str
    meal_type: str  # breakfast, lunch, dinner, snack
    day: int
    ingredients: list[Ingredient]
    total_calories: float
    total_protein_grams: float
    total_carbs_grams: float
    total_fat_grams: float


class ShoppingItem(BaseModel):
    ingredient: str
    total_grams: float
    calories: float
    protein_grams: float
    carbs_grams: float
    fat_grams: float


class NutritionStats(BaseModel):
    total_calories: float
    total_protein_grams: float
    total_carbs_grams: float
    total_fat_grams: float
    average_daily_calories: float


class MealPlanResponse(BaseModel):
    days: list[dict]
    shopping_list: list[ShoppingItem]
    nutrition_stats: NutritionStats
    goals: NutritionGoals
    generated_at: str


class NutritionLookupRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Food item to look up")
    limit: int = Field(default=5, ge=1, le=20, description="Number of results")


class NutritionLookupResult(BaseModel):
    name: str
    brand: Optional[str]
    calories_per_100g: float
    protein_per_100g: float
    carbs_per_100g: float
    fat_per_100g: float
    fiber_per_100g: float
    openfoodfacts_url: Optional[str]


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    version: str
