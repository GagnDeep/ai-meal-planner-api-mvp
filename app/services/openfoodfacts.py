from typing import Any

import httpx

from app.config import get_settings
from app.db import get_cached_food, set_cached_food
from app.schemas import FoodProduct, NutritionLookupResponse, NutritionSummary


class OpenFoodFactsClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def lookup(self, query: str) -> NutritionLookupResponse:
        normalized_query = query.strip().lower()
        cached_payload = get_cached_food(normalized_query)
        if cached_payload:
            return NutritionLookupResponse(
                query=query,
                results=[FoodProduct(**item, cached=True) for item in cached_payload["results"]],
            )

        params = {
            "search_terms": query,
            "search_simple": 1,
            "action": "process",
            "json": 1,
            "page_size": self.settings.openfoodfacts_page_size,
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                f"{self.settings.openfoodfacts_base_url}/cgi/search.pl",
                params=params,
            )
            response.raise_for_status()
        products = self._normalize_products(response.json())
        payload = {"results": [product.model_dump() for product in products]}
        set_cached_food(normalized_query, payload)
        return NutritionLookupResponse(query=query, results=products)

    def _normalize_products(self, payload: dict[str, Any]) -> list[FoodProduct]:
        results: list[FoodProduct] = []
        for product in payload.get("products", []):
            nutriments = product.get("nutriments", {})
            name = product.get("product_name") or product.get("generic_name")
            if not name:
                continue
            results.append(
                FoodProduct(
                    name=name,
                    brand=product.get("brands"),
                    serving_size=product.get("serving_size"),
                    nutrition_per_100g=NutritionSummary(
                        calories=float(nutriments.get("energy-kcal_100g", 0) or 0),
                        protein=float(nutriments.get("proteins_100g", 0) or 0),
                        fat=float(nutriments.get("fat_100g", 0) or 0),
                        carbs=float(nutriments.get("carbohydrates_100g", 0) or 0),
                    ),
                )
            )
        return results[: self.settings.openfoodfacts_page_size]
