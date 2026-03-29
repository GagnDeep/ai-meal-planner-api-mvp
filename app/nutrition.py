"""OpenFoodFacts API integration with SQLite caching."""
import json
import re
from datetime import datetime, timezone, timedelta
from typing import Any
import httpx
from app.config import CACHE_TTL_HOURS, OPENFOODFACTS_BASE
from app.database import cache_get, cache_set


# Internal food database for deterministic fallback
INTERNAL_FOODS: dict[str, dict[str, Any]] = {
    # Proteins
    "chicken breast": {"cal": 165, "protein": 31, "carbs": 0, "fat": 3.6, "fiber": 0},
    "salmon": {"cal": 208, "protein": 20, "carbs": 0, "fat": 13, "fiber": 0},
    "eggs": {"cal": 155, "protein": 13, "carbs": 1.1, "fat": 11, "fiber": 0},
    "Greek yogurt": {"cal": 97, "protein": 17, "carbs": 6, "fat": 0.7, "fiber": 0},
    "cottage cheese": {"cal": 98, "protein": 11, "carbs": 3.4, "fat": 4.3, "fiber": 0},
    "ground beef": {"cal": 250, "protein": 26, "carbs": 0, "fat": 15, "fiber": 0},
    "tofu": {"cal": 76, "protein": 8, "carbs": 1.9, "fat": 4.8, "fiber": 0.3},
    "lentils": {"cal": 116, "protein": 9, "carbs": 20, "fat": 0.4, "fiber": 8},
    "black beans": {"cal": 132, "protein": 8.9, "carbs": 24, "fat": 0.5, "fiber": 8.7},
    "tuna": {"cal": 132, "protein": 28, "carbs": 0, "fat": 1, "fiber": 0},
    # Carbs
    "rice": {"cal": 130, "protein": 2.7, "carbs": 28, "fat": 0.3, "fiber": 0.4},
    "oats": {"cal": 389, "protein": 16.9, "carbs": 66, "fat": 6.9, "fiber": 11},
    "sweet potato": {"cal": 86, "protein": 1.6, "carbs": 20, "fat": 0.1, "fiber": 3},
    "quinoa": {"cal": 120, "protein": 4.4, "carbs": 21, "fat": 1.9, "fiber": 2.8},
    "pasta": {"cal": 131, "protein": 5, "carbs": 25, "fat": 1.1, "fiber": 1.8},
    "bread": {"cal": 265, "protein": 9, "carbs": 49, "fat": 3.2, "fiber": 2.7},
    "banana": {"cal": 89, "protein": 1.1, "carbs": 23, "fat": 0.3, "fiber": 2.6},
    "potato": {"cal": 77, "protein": 2, "carbs": 17, "fat": 0.1, "fiber": 2.2},
    # Fats
    "olive oil": {"cal": 884, "protein": 0, "carbs": 0, "fat": 100, "fiber": 0},
    "avocado": {"cal": 160, "protein": 2, "carbs": 9, "fat": 15, "fiber": 7},
    "almonds": {"cal": 579, "protein": 21, "carbs": 22, "fat": 50, "fiber": 13},
    "peanut butter": {"cal": 588, "protein": 25, "carbs": 20, "fat": 50, "fiber": 6},
    "cheese": {"cal": 402, "protein": 25, "carbs": 1.3, "fat": 33, "fiber": 0},
    # Vegetables
    "broccoli": {"cal": 34, "protein": 2.8, "carbs": 7, "fat": 0.4, "fiber": 2.6},
    "spinach": {"cal": 23, "protein": 2.9, "carbs": 3.6, "fat": 0.4, "fiber": 2.2},
    "carrots": {"cal": 41, "protein": 0.9, "carbs": 10, "fat": 0.2, "fiber": 2.8},
    "tomatoes": {"cal": 18, "protein": 0.9, "carbs": 3.9, "fat": 0.2, "fiber": 1.2},
    "bell pepper": {"cal": 31, "protein": 1, "carbs": 6, "fat": 0.3, "fiber": 2.1},
    "cucumber": {"cal": 15, "protein": 0.7, "carbs": 3.6, "fat": 0.1, "fiber": 0.5},
    "onion": {"cal": 40, "protein": 1.1, "carbs": 9.3, "fat": 0.1, "fiber": 1.7},
    "mushrooms": {"cal": 22, "protein": 3.1, "carbs": 3.3, "fat": 0.3, "fiber": 1},
    "zucchini": {"cal": 17, "protein": 1.2, "carbs": 3.1, "fat": 0.3, "fiber": 1},
    "lettuce": {"cal": 15, "protein": 1.4, "carbs": 2.9, "fat": 0.2, "fiber": 1.3},
    # Fruits
    "apple": {"cal": 52, "protein": 0.3, "carbs": 14, "fat": 0.2, "fiber": 2.4},
    "orange": {"cal": 47, "protein": 0.9, "carbs": 12, "fat": 0.1, "fiber": 2.4},
    "strawberries": {"cal": 32, "protein": 0.7, "carbs": 7.7, "fat": 0.3, "fiber": 2},
    "blueberries": {"cal": 57, "protein": 0.7, "carbs": 14, "fat": 0.3, "fiber": 2.4},
    "mango": {"cal": 60, "protein": 0.8, "carbs": 15, "fat": 0.4, "fiber": 1.6},
    # Breakfast
    "granola": {"cal": 471, "protein": 10, "carbs": 64, "fat": 20, "fiber": 5.3},
    "milk": {"cal": 42, "protein": 3.4, "carbs": 5, "fat": 1, "fiber": 0},
    "whey protein": {"cal": 120, "protein": 24, "carbs": 3, "fat": 1.5, "fiber": 0},
    "honey": {"cal": 304, "protein": 0.3, "carbs": 82, "fat": 0, "fiber": 0.2},
    # Other
    "hummus": {"cal": 166, "protein": 7.9, "carbs": 14, "fat": 9.6, "fiber": 6},
    "tortilla": {"cal": 312, "protein": 8.3, "carbs": 52, "fat": 8.3, "fiber": 3.1},
    "soup": {"cal": 50, "protein": 2, "carbs": 8, "fat": 1, "fiber": 1},
}


def _is_cache_valid(cached_at: str) -> bool:
    try:
        cached = datetime.fromisoformat(cached_at.replace("Z", "+00:00"))
        age = datetime.now(timezone.utc) - cached
        return age < timedelta(hours=CACHE_TTL_HOURS)
    except Exception:
        return False


async def search_food(query: str, limit: int = 5) -> list[dict[str, Any]]:
    """Search OpenFoodFacts for a food item, with local cache + internal DB fallback."""
    cache_key = f"search:{query}:{limit}"
    cached = cache_get(cache_key)
    if cached:
        data = json.loads(cached)
        if _is_cache_valid(data.get("_cached_at", "")):
            return data.get("results", [])

    # Try internal database first (fastest)
    results = []
    query_lower = query.lower()
    for name, nutrition in INTERNAL_FOODS.items():
        if query_lower in name or name in query_lower:
            results.append({
                "name": name.title(),
                "brand": None,
                "calories_per_100g": nutrition["cal"],
                "protein_per_100g": nutrition["protein"],
                "carbs_per_100g": nutrition["carbs"],
                "fat_per_100g": nutrition["fat"],
                "fiber_per_100g": nutrition["fiber"],
                "openfoodfacts_url": None,
            })
            if len(results) >= limit:
                break

    # Fetch from OpenFoodFacts
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            url = f"{OPENFOODFACTS_BASE}/search"
            resp = await client.get(url, params={
                "search_terms": query,
                "page_size": limit,
                "fields": "code,product_name,brands,nutriments",
                "json": 1,
            })
            if resp.status_code == 200:
                data = resp.json()
                products = data.get("products", [])
                for p in products:
                    nutriments = p.get("nutriments", {})
                    results.append({
                        "name": p.get("product_name", query) or query,
                        "brand": p.get("brands"),
                        "calories_per_100g": float(nutriments.get("energy-kcal_100g", 0)),
                        "protein_per_100g": float(nutriments.get("proteins_100g", 0)),
                        "carbs_per_100g": float(nutriments.get("carbohydrates_100g", 0)),
                        "fat_per_100g": float(nutriments.get("fat_100g", 0)),
                        "fiber_per_100g": float(nutriments.get("fiber_100g", 0)),
                        "openfoodfacts_url": f"https://world.openfoodfacts.org/product/{p.get('code', '')}",
                    })
    except Exception:
        pass  # Fall back to internal DB only

    # De-duplicate by name
    seen = set()
    unique = []
    for r in results:
        key = r["name"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(r)

    # Cache result
    cache_data = {"results": unique[:limit], "_cached_at": datetime.now(timezone.utc).isoformat()}
    cache_set(cache_key, json.dumps(cache_data))
    return unique[:limit]
