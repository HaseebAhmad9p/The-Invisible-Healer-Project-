# Chat Flow (Case 1)

## Purpose

This document explains the Case 1 chat flow where the user already knows their health issue. It covers the state machine, how symptoms are selected, how questions are asked, and how recommendations are generated.

## What We Implemented

- Case 1 handler for known health issues.
- Symptom selection via disease_symptoms link table.
- Follow-up questions embedded in symptom records.
- Recommendation flow based on baseline and symptom-specific data.
- LLM rephrasing with caching.

## How It Works

### Flow Steps

```
1. User provides health issue name
2. System matches health issue
3. Load related symptoms
4. Ask symptom presence (yes/no)
5. Ask follow-up questions (if present)
6. Store answers
7. Generate recommendations
```

### State Machine

```
initial
 -> matched_issue
 -> asking_symptoms
 -> asking_questions
 -> recommendations
 -> completed
```

### Symptom Selection

- Uses the disease_symptoms table to find related symptoms.
- Includes weights and hallmark flags to prioritize questions.

### Questions

- Embedded in the symptom record.
- The LLM rephrases question text.
- Answers are stored in session state.

### Recommendations

- Baseline recommendations from the health issue record.
- Symptom-linked remedies/products are added based on confirmed symptoms.

## Why It Exists

- Ensures consistent, data-driven guidance.
- Avoids LLM-generated medical content.
- Scales with curated content from the admin system.

## Key Files

- `backend/app/services/chat/case1_handler.py`
- `backend/app/services/chat/health_issue_service.py`
- `backend/app/services/chat/symptom_service.py`
- `backend/app/services/chat/recommendation_service.py`
- `backend/app/services/llm_service.py`
