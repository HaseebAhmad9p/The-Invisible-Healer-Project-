# Chat Intake & Follow‑Up Improvements (2026‑01‑28)

This document records backend improvements to safety handling and follow‑up logic in the chat flow.

## Summary

1) **Red‑flag escalation during intake/questions**  
   The system now detects urgent symptoms in the user’s message while the Case 1 flow is still collecting symptoms/questions. If a red‑flag is detected, the bot returns an urgent message immediately (without continuing the question chain).

2) **Yes/No clarification instead of auto‑yes**  
   Yes/No parsing no longer treats general statements (e.g., “I am having difficulty breathing”) as “yes.” If the response is unclear, the same question is re‑asked to get a clean yes/no.

3) **Follow‑up answers from linked items**  
   Follow‑up questions can now resolve and respond using data and documentation from linked items (products, remedies, foods, symptoms), even if the user doesn’t explicitly say “product” or “food.”

## Why This Was Needed

- Users were reporting urgent symptoms (e.g., difficulty breathing) but the flow continued asking non‑urgent questions instead of escalating.
- The parser interpreted most sentences containing “I am / I have” as **Yes**, resulting in incorrect answers.
- Follow‑up questions about linked items (like foods or symptoms) were routed to the generic help text instead of being answered from the knowledge base.

## Behavior Details

### Red‑Flag Escalation

During Case 1 states:
- `initial`
- `checking_symptom`
- `asking_questions`

If the message matches red‑flag language (e.g., “difficulty breathing”, “chest pain”, “high fever”), the bot responds with an urgent action message and does **not** advance the flow.

The response is based on the red‑flag urgency:
- **emergency** → “Go to emergency / call emergency services”
- **urgent** → “Seek urgent care / same‑day evaluation”
- **clinician_soon** → “Book a consultation soon”

### Yes/No Clarification

The yes/no parser now:
1) Detects clear yes/no words.
2) Returns **None** if unclear.
3) The flow re‑asks the same question if `None`.

This prevents accidental “yes” for unrelated text.

### Linked Follow‑Up Answers

Follow‑up questions now search:
1) Recommended items from the session (baseline + symptom‑linked)
2) Any linked foods/symptoms

If a mention is found, it replies using the item’s:
- basic fields
- documentation (`content_text`/`content_html`)

## Files Updated

- `backend/app/services/chat/case1_handler.py`  
  Added red‑flag detection during intake and clarification for unclear yes/no.

- `backend/app/services/llm_service.py`  
  Updated yes/no parsing to return `None` when unclear.

- `backend/app/services/chat/post_recomendation_service.py`  
  Expanded follow‑up routing to linked items (products/remedies/foods/symptoms).

## Next Optional Enhancements

- Make red‑flag matching fully data‑driven using `red_flags.triggers` rules instead of keyword matching.
- Add a short “recommended context list” in follow‑up replies so users know which linked items the system is referencing.
