# Chat Services Folder

This folder contains the main conversation engine for the app.

## Main files

- `flow_dispatcher.py`: picks the active chat track and hands off to the right handler
- `session_manager.py`: creates, loads, persists, and rebuilds chat session state
- `health_issue_service.py`: health issue lookup and scoring logic
- `symptom_service.py`: symptom lookup and matching logic
- `greeting_service.py`: greeting detection and cleanup
- `post_recomendation_service.py`: follow-up handling after recommendations
- `text_normalizer.py`: normalizes assistant-facing output text
- `case_1_handler/`: first-pass flow handlers
- `followup/`: follow-up pipeline
- `llm_router/`: route-based detail answering
- `recommendation/`: recommendation builders

## Main workflow

1. The chat API loads or creates a session through `session_manager.py`.
2. `flow_dispatcher.py` decides whether the user is in a health issue, symptom, product, remedy, food, or follow-up track.
3. A case-specific handler or follow-up pipeline generates the next answer.
4. Recommendations and citations are built from orchestrated datasets.
5. The updated session is persisted back to Supabase.

## Key characteristics

- strongly stateful
- built around case_1 track routing
- heavily dependent on orchestrator datasets
- mixes deterministic logic with selective LLM formatting

This folder is the core of the end-user chat experience.
