# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the agent
python -m agent.main "chicken, garlic, lemon"
python -m agent.main chicken garlic lemon
python -m agent.main   # interactive prompt
```

## Architecture

This is a Python AI agent that takes ingredients as input, searches for matching recipes, and writes a summarized recipe collection to a Google Doc.

**Agentic loop** (`agent/agent.py`): Uses the Anthropic Python SDK with `claude-opus-4-6`. Claude drives the workflow by calling two tools in sequence:
1. `search_recipes` → fetches recipe data
2. `create_google_doc` → writes the summary and returns a URL

The loop runs until `stop_reason == "end_turn"`. Tool results are fed back as `user` messages.

**Recipe search** (`agent/tools/recipe_search.py`): Queries [TheMealDB](https://www.themealdb.com) (free, no API key). For multiple ingredients, it searches each independently and ranks meals by how many ingredients match, then fetches full details for the top results.

**Google Docs** (`agent/tools/google_doc.py`): Uses a service account (`credentials.json`) with the Google Docs and Drive APIs. After inserting text, it applies `HEADING_1`/`HEADING_2` paragraph styles by walking the content line-by-line and tracking character indices. If `SHARE_WITH_EMAIL` is set, the doc is shared with that address.

**Summarization helpers** (`agent/tools/summarize_recipe.py`): Truncates long instruction text and formats raw recipe dicts into strings suitable for the Claude prompt. The actual prose summarization is done by Claude.

## Configuration

All secrets and paths live in `.env`:

| Variable | Purpose |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API access |
| `GOOGLE_CREDENTIALS_PATH` | Path to service account JSON (default: `credentials.json`) |
| `SHARE_WITH_EMAIL` | Email to share created Google Docs with (optional) |

## Google Docs Setup

Requires a one-time Google Cloud setup:
1. Enable **Google Docs API** and **Google Drive API** in a GCP project.
2. Create a Service Account and download its JSON key.
3. Save the key as `credentials.json` (or update `GOOGLE_CREDENTIALS_PATH`).
