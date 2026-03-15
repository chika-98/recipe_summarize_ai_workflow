"""
Entry point for the Recipe AI Agent.

Usage:
    python -m agent.main "chicken, garlic, lemon"
    python -m agent.main chicken garlic lemon
    python -m agent.main          # prompts interactively
"""

import os
import sys

from dotenv import load_dotenv

# Load .env from project root (one level up from this file)
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

from .agent import run_agent


def main() -> None:
    if len(sys.argv) > 1:
        # Support both "chicken, garlic, lemon" and chicken garlic lemon
        raw = " ".join(sys.argv[1:])
        ingredients = [i.strip() for i in raw.split(",") if i.strip()]
    else:
        raw = input("Enter ingredients (comma-separated): ").strip()
        ingredients = [i.strip() for i in raw.split(",") if i.strip()]

    if not ingredients:
        print("No ingredients provided. Exiting.")
        sys.exit(1)

    print(f"\nIngredients: {', '.join(ingredients)}\n")

    result = run_agent(ingredients)
    print("\n" + result)


if __name__ == "__main__":
    main()
