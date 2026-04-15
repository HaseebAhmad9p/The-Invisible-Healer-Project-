# LLM Router Folder

This folder provides a route-based system for detailed knowledge-style answers.

## Main files

- `routes.py`: route definitions and prompt builders
- `fetchers.py`: pulls the exact dataset slices needed for each route
- `formatters.py`: turns fetched data into response text
- `utils.py`: text normalization, matching, and small helper utilities

## How this folder works

1. A follow-up or info request is mapped to a route.
2. `fetchers.py` loads the right dataset context from the orchestrator.
3. `formatters.py` turns that structured context into a user-facing reply.
4. Utilities handle text cleanup, matching, and summarization support.

## Main design goal

Instead of one generic LLM prompt for every question, this folder uses route-specific fetch and format logic so answers stay closer to the stored data.

This folder is the structured responder for detailed entity questions.
