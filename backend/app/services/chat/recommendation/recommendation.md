# Recommendation Folder

This folder builds the recommendation panels used by the chat flows.

## Main files

- `service.py`: top-level recommendation service wrapper
- `health_issue.py`: recommendation builder for health issue flows
- `symptom.py`: recommendation builder for symptom flows
- `base.py`: shared helper logic for dosage, docs, overlap, and product decisions
- `data_access.py`: common dataset access helpers
- `data_fetchers.py`: focused fetch helpers for foods and red flags
- `formatter.py`: converts a structured recommendation into readable Markdown text
- `followup_context.py`: rebuilds follow-up context for session reloads

## How this folder works

1. Gather relevant health issue, symptom, product, remedy, food, and safety data.
2. Build structured recommendation blocks.
3. Merge supporting ingredient docs and product decisions where needed.
4. Format the result into consistent user-facing text.
5. Save or rebuild follow-up context so later questions can reference the same recommendation set.

This folder is responsible for turning structured clinical content into the recommendation output shown in chat.
