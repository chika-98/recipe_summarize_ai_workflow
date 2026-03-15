"""
Recipe AI Agent — powered by Claude claude-opus-4-6.

The agent receives a list of ingredients from the user, then:
1. Calls the `search_recipes` tool to fetch matching recipes from TheMealDB.
2. Summarizes the recipes into a clean, human-readable format.
3. Calls the `create_google_doc` tool to save the summary to a Google Doc.
4. Returns the Google Doc URL to the caller.
"""

import json

import anthropic

from .tools.recipe_search import search_recipes
from .tools.google_doc import create_recipe_google_doc
from .tools.summarize_recipe import format_recipe_for_prompt


# ---------------------------------------------------------------------------
# Tool definitions passed to Claude
# ---------------------------------------------------------------------------

_TOOLS = [
    {
        "name": "search_recipes",
        "description": (
            "Search for recipes using TheMealDB based on a list of ingredients. "
            "Returns up to 5 recipes ranked by how many of the given ingredients "
            "they use, including full ingredient lists and cooking instructions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ingredients": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of ingredients the user has on hand.",
                }
            },
            "required": ["ingredients"],
        },
    },
    {
        "name": "create_google_doc",
        "description": (
            "Create a Google Doc containing the formatted recipe summary. "
            "The document title and content are written by you. "
            "Returns the URL of the created document."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "Title for the Google Doc (e.g. 'Recipe Ideas for Chicken & Garlic').",
                },
                "content": {
                    "type": "string",
                    "description": (
                        "The full formatted text to insert into the Google Doc. "
                        "Structure it with a title line, then numbered recipe sections "
                        "each containing: name, summary, key ingredients, and step-by-step instructions."
                    ),
                },
            },
            "required": ["title", "content"],
        },
    },
]


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

_SYSTEM_PROMPT = """\
You are a helpful culinary assistant. Your job is to:
1. Search for recipes that match the user's available ingredients.
2. Write a clear, well-structured summary of each recipe.
3. Save the summaries to a Google Doc and share the link with the user.

When writing the Google Doc content, use this structure:
- First line: the document title (will be formatted as a large heading)
- A short intro paragraph mentioning which ingredients were used
- Numbered recipes (e.g. "1. Recipe Name") — each gets a heading automatically
  - Brief description (1–2 sentences)
  - Ingredients (bullet list)
  - Step-by-step instructions (concise, numbered)
  - Cuisine / category info

Keep the tone friendly and practical.
"""


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

def run_agent(ingredients: list[str]) -> str:
    """
    Run the recipe agent for the given list of ingredients.

    Returns a final message string (including the Google Doc URL if successful).
    """
    client = anthropic.Anthropic()

    messages = [
        {
            "role": "user",
            "content": (
                f"I have these ingredients: {', '.join(ingredients)}. "
                "Please find recipes I can make, summarize them nicely, "
                "and save everything to a Google Doc."
            ),
        }
    ]

    print("Starting agent...")

    while True:
        response = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=4096,
            system=_SYSTEM_PROMPT,
            tools=_TOOLS,
            messages=messages,
        )

        # Append assistant turn to history
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            # Extract the final text response
            for block in response.content:
                if block.type == "text":
                    return block.text
            return "Done."

        if response.stop_reason != "tool_use":
            # Unexpected stop reason
            return f"Stopped unexpectedly: {response.stop_reason}"

        # Execute tool calls and collect results
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            print(f"  → Calling tool: {block.name}({list(block.input.keys())})")

            if block.name == "search_recipes":
                recipes = search_recipes(block.input["ingredients"])
                if recipes:
                    # Format each recipe for the prompt to keep token count reasonable
                    formatted = [format_recipe_for_prompt(r) for r in recipes]
                    result_text = f"Found {len(recipes)} recipes:\n\n" + "\n\n---\n\n".join(formatted)
                else:
                    result_text = "No recipes found for the given ingredients."
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result_text}
                )

            elif block.name == "create_google_doc":
                try:
                    url = create_recipe_google_doc(
                        title=block.input["title"],
                        content=block.input["content"],
                    )
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"Google Doc created successfully: {url}",
                        }
                    )
                except FileNotFoundError as e:
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"Error: {e}",
                            "is_error": True,
                        }
                    )
                except Exception as e:
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"Failed to create Google Doc: {e}",
                            "is_error": True,
                        }
                    )
            else:
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": f"Unknown tool: {block.name}",
                        "is_error": True,
                    }
                )

        messages.append({"role": "user", "content": tool_results})
