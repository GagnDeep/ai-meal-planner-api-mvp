"""App configuration."""
import os

DATABASE_PATH = os.getenv("DATABASE_PATH", "meal_planner.db")
OPENFOODFACTS_BASE = "https://world.openfoodfacts.org/api/v2"
CACHE_TTL_HOURS = 24
