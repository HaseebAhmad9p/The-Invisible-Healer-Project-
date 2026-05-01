# Session Management

## Purpose

Session management stores the conversation state, confirmed symptoms, and progress through the chat flow. It ensures a user can continue a conversation without losing context.

## What We Implemented

- SessionManager with in-memory cache and DB persistence.
- Supabase chat_sessions and chat_messages tables.
- Session reset and message save operations.
- Reconstruction of sessions from stored data.

## How It Works

### Session Flow

```
User sends message
 -> SessionManager get_session
 -> Load from cache or DB
 -> Update session state
 -> Save session state
 -> Save message
```

### Stored State

- case type
- phase / state
- health_issue_id
- symptoms_to_check
- confirmed_symptoms
- current_symptom_index
- current_question_index
- answers

### Reconstruction

On load:
- Pull session record from DB.
- Resolve symptom ids and health issue via orchestrator datasets.
- Load chat messages ordered by timestamp.

## Why It Exists

- Ensures continuity in multi-step conversations.
- Prevents loss of context across requests.
- Enables future analytics and history review.

## Key Files

- `backend/app/services/chat/session_manager.py`
- `backend/app/services/storage/supabase_store.py`
- `backend/app/api/v1/chat_history.py`
