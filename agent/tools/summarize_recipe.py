"""
Summarization helpers for recipe data.

The main summarization is handled by Claude inside agent.py.
This module provides utilities for truncating long instruction text
so it fits comfortably inside the Claude context window.
"""


def truncate_instructions(instructions: str, max_chars: int = 1500) -> str:
    """Truncate recipe instructions to avoid overly long tool results."""
    if len(instructions) <= max_chars:
        return instructions
    cutoff = instructions.rfind(". ", 0, max_chars)
    if cutoff == -1:
        cutoff = max_chars
    return instructions[: cutoff + 1] + " [...]"


def format_recipe_for_prompt(recipe: dict) -> str:
    """
    Format a single recipe dict into a readable string suitable for the Claude prompt.
    """
    lines = [
        f"Name: {recipe['name']}",
        f"Category: {recipe.get('category', 'N/A')} | Cuisine: {recipe.get('area', 'N/A')}",
        "",
        "Ingredients:",
        *[f"  - {ing}" for ing in recipe.get("ingredients", [])],
        "",
        "Instructions:",
        truncate_instructions(recipe.get("instructions", "No instructions available.")),
        "",
        f"Source: {recipe.get('source', 'TheMealDB')}",
    ]
    return "\n".join(lines)
