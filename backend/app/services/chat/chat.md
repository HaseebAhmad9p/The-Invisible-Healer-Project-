# Chat Services Folder

This folder contains the main conversation engine for the app.

## Main files

- `flow_dispatcher.py`: picks the active chat track and hands off to the right handler
- `intent_router.py`: model-based intent router with RAG evidence
- `session_manager.py`: creates, loads, persists, and rebuilds chat session state
- `health_issue_service.py`: health issue lookup and scoring logic
- `symptom_service.py`: symptom lookup and matching logic
- `post_recomendation_service.py`: RAG-based follow-up handling after recommendations
- `text_normalizer.py`: normalizes assistant-facing output text
- `case_1_handler/`: first-pass flow handlers
- `followup/`: entity/doc helper utilities
- `recommendation/`: recommendation builders

## Main workflow

1. The chat API loads or creates a session through `session_manager.py`.
2. `intent_router.py` decides whether the message is basic Q&A, guided care, existing flow continuation, follow-up, emergency, or clarification.
3. Basic Q&A and follow-up questions use RAG over indexed admin chunks.
4. Guided handlers continue only health issue, derived health issue, and symptom flows.
5. Recommendations and citations are built from orchestrated datasets.
5. The updated session is persisted back to Supabase.

## Key characteristics

- strongly stateful
- built around model-based intent routing plus guided case_1 tracks
- heavily dependent on orchestrator datasets
- uses RAG for knowledge answers and LLM routing for user intent

This folder is the core of the end-user chat experience.
