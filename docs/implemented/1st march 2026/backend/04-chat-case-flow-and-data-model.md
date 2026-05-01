# Chat Case Flow And Data Model

## Route Entry
- Endpoint: `POST /api/v1/chat/message`
- File: `backend/app/api/v1/chat.py`
- Flow:
  1. Require authenticated user + CSRF (dependency-based).
  2. Load session via `SessionManager` with owner checks.
  3. Handle global greeting shortcut.
  4. Route via `dispatch_chat(...)`.

## Dispatcher Behavior
- File: `backend/app/services/chat/flow_dispatcher.py`
- Current routing order:
  1. Try health issue match first.
  2. If no health issue match, try symptom match.
  3. Symptom match currently primes Case 1 with derived health-issue context.
  4. Fallback message if no matches.

## Case Handlers
- Active Case 1 handler:
  - `backend/app/services/chat/case_1_handler/health_issue_flow.py`
- Case 2 implementation exists in:
  - `backend/app/services/chat/case_1_handler/symptom_flow.py`
  - but is not currently wired from dispatcher.

## Session State Model
Core session fields include:
- `case`
- `state`
- `health_issue`, `health_issue_id`
- `symptoms_to_check`, `confirmed_symptoms`
- `answers`
- `question_product_decisions`
- `foods_to_include`, `foods_to_avoid`
- derived-from-symptom flags:
  - `health_issue_copy_from_symptom`
  - `health_issue_is_derived_from_symptom`
  - `derived_from_symptom_id`

Source: `backend/app/services/chat/session_manager.py`

## Recommendation Assembly
- Service: `backend/app/services/chat/recommendation/service.py`
- Inputs:
  - baseline health issue product/remedy IDs
  - symptom-linked product/remedy links
  - question decision branches
  - foods include/avoid links
  - red flag links
- Output:
  - recommendation context consumed by chat and prescription preview.

## Prescription Preview Endpoint
- Endpoint: `GET /api/v1/chat/prescription/{session_id}`
- Adds:
  - condition metadata
  - products/remedies
  - foods include/avoid
  - recommended doctor
  - condition image/video fields when available

## Why This Design Exists
- Preserve clinical content in curated DB relationships.
- Keep LLM as assistant for language quality, not source of medical truth.
- Maintain session continuity and follow-up explainability.
