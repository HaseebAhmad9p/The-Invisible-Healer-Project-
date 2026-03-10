# Recommendation Follow‑Up Q&A (Port Summary)

Date: 2026-01-27
Scope: Follow up questions done by the team.

---

## Purpose
After recommendations are shown, users ask follow‑up questions like:
- “What is this product?”
- “How much should I take?”
- “What are the warnings?”
- “Why did you recommend this?”

This port improves the post‑recommendation handling so the system can answer those questions using the curated database (no outside data).

---

## What Was Brought Over

### 1) Richer follow‑up handler
**File updated:** `backend/app/services/chat/post_recomendation_service.py`

The handler now includes:
- **Expanded intent detection** (products, remedies, red flags, explain/recap, reset).
- **Field‑level intent detection** (dosage, directions, duration, warnings, ingredients, uses, interactions, alternatives).
- **Global lookup** (can answer questions about any product/remedy in the database, not only the recommended list).
- **Improved matching**:
  - Direct name containment
  - Token overlap scoring
  - Top‑match suggestions when unclear
- **Symptom‑like message detection**:
  - If the user is describing symptoms again, the flow can restart.
- **Guidance when no intent is detected**:
  - Returns a helpful “How to ask” message instead of a dead end.
- **Safety note** in detailed answers (generic non‑blocking disclaimer).

### 2) Case 1 guard added
**File updated:** `backend/app/services/chat/case1_handler.py`

A guard was added to prevent missing keys:
- `session.setdefault("answers", {})` so the flow doesn’t break if the answers structure wasn’t created.

The restart/help message was aligned with the new follow‑up messaging style.

---

## Key Behaviors (How It Works)

1) **User asks a follow‑up question** after recommendations.
2) The system detects intent:
   - Product / Remedy / Red flag / Explain / Reset / Symptom‑like
3) If product/remedy:
   - It searches recommended items first, then entire dataset.
   - If still unclear, it shows top matches and asks the user to pick.
4) If red‑flag or explain:
   - It summarizes and shows saved red‑flag details.
5) If the question is unclear:
   - It returns a friendly guide with examples of valid questions.
6) If user appears to be describing new symptoms:
   - It restarts the symptom‑finding flow.

---

## Files Changed

- `backend/app/services/chat/post_recomendation_service.py`
  - Replaced the previous minimal handler with the employee logic.

- `backend/app/services/chat/case1_handler.py`
  - Added answers guard.
  - Updated restart/help message to match the new follow‑up flow.

---

## Why This is Safe / Production‑Ready
- Uses **only internal database content**, no external data.
- Handles ambiguous user requests with **top‑match suggestions**.
- Prevents broken sessions with `answers` guard.
- Includes basic **safety note** in content responses.

---

## Optional Next Step (Not done yet)
If you want:
- Add response links to the Library (health issues/products/remedies) inside follow‑up answers.
- Add a “recommended items context” list to guide users toward what the system already suggested.

