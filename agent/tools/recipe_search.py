"""
Recipe search tool using TheMealDB API (free, no API key required).
Searches for meals by ingredients and returns full recipe details.
"""

from __future__ import annotations

import requests
from collections import Counter


BASE_URL = "https://www.themealdb.com/api/json/v1/1"


def _filter_by_ingredient(ingredient: str) -> list[str]:
    """Return list of meal IDs that use the given ingredient."""
    ingredient_query = ingredient.strip().replace(" ", "_")
    resp = requests.get(f"{BASE_URL}/filter.php", params={"i": ingredient_query}, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    meals = data.get("meals") or []
    return [meal["idMeal"] for meal in meals]


def _get_meal_details(meal_id: str) -> dict | None:
    """Fetch full details for a meal by ID."""
    resp = requests.get(f"{BASE_URL}/lookup.php", params={"i": meal_id}, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    meals = data.get("meals") or []
    if not meals:
        return None

    meal = meals[0]

    # Extract ingredients and measures (TheMealDB stores them as strIngredient1..20)
    ingredients = []
    for i in range(1, 21):
        ingredient = meal.get(f"strIngredient{i}", "").strip()
        measure = meal.get(f"strMeasure{i}", "").strip()
        if ingredient:
            entry = f"{measure} {ingredient}".strip() if measure else ingredient
            ingredients.append(entry)

    return {
        "id": meal["idMeal"],
        "name": meal["strMeal"],
        "category": meal.get("strCategory", ""),
        "area": meal.get("strArea", ""),
        "instructions": meal.get("strInstructions", ""),
        "ingredients": ingredients,
        "thumbnail": meal.get("strMealThumb", ""),
        "source": meal.get("strSource") or "https://www.themealdb.com",
        "tags": meal.get("strTags", ""),
    }


def search_recipes(ingredients: list[str], max_results: int = 5) -> list[dict]:
    """
    Search for recipes that use the provided ingredients.

    Ranks meals by how many of the given ingredients they match,
    then returns full details for the top results.

    Args:
        ingredients: List of ingredient names (e.g. ["chicken", "garlic", "lemon"])
        max_results: Maximum number of recipes to return

    Returns:
        List of recipe dicts with name, ingredients, instructions, etc.
    """
    if not ingredients:
        return []

    # Count how many input ingredients each meal matches
    meal_counter: Counter = Counter()
    for ingredient in ingredients:
        try:
            meal_ids = _filter_by_ingredient(ingredient)
            for mid in meal_ids:
                meal_counter[mid] += 1
        except requests.RequestException:
            continue  # Skip if one ingredient lookup fails

    if not meal_counter:
        return []

    # Pick top meals by match count (ties broken by API order)
    top_ids = [mid for mid, _ in meal_counter.most_common(max_results)]

    recipes = []
    for meal_id in top_ids:
        try:
            details = _get_meal_details(meal_id)
            if details:
                recipes.append(details)
        except requests.RequestException:
            continue

    return recipes
