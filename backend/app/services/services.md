# Services Folder

This folder is the main business-logic layer of the backend.

## Main contents

- `auth/`: custom authentication service
- `chat/`: unified chat engine and follow-up logic
- `storage/`: Supabase persistence abstraction
- `validators/`: referential integrity and cleanup helpers
- `llm_service.py`: natural-language wording and parsing helpers with cache support
- `runtime_config_service.py`: runtime policy loading and updates

## How this folder works

1. Routers call service functions or service classes.
2. Services read from the orchestrator or storage layer.
3. Writes go through the Supabase store.
4. The orchestrator cache is invalidated when data changes.
5. Schemas shape the final HTTP responses.

## Folder roles

- auth handles app login and session lifecycle
- chat handles conversational state, routing, and recommendations
- storage is the DB bridge
- validators prevent broken relationships and unsafe deletes
- llm_service handles rephrasing and structured parsing with multi-level caching

This folder is where the backend's actual application behavior lives.
