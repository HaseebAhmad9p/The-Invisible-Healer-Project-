# Recommendation Follow-up System

## Purpose

Handle user questions after prescriptions within the same session. The system should answer only from curated data, using session context to resolve references like "this" or "that". The LLM is used only for rephrasing and natural tone, not for medical content.

## What We Will Build

- A session-aware follow-up router.
- Deterministic intent and entity resolution.
- Retrieval from curated datasets only.
- Safe fallbacks and clarification prompts.
- Optional LLM rephrasing for readability.

## Why This Approach

- All data stays grounded in our database.
- No model training or uncontrolled generation is required.
- Session context gives high accuracy without guessing.
- Easier to test and audit for safety.

## How It Works (High Level)

```
User asks a follow-up question
  -> Use session recommendation_context
  -> Resolve entity (food/product/remedy/video/blog/doctor)
  -> Resolve intent (why, what is, how to use, warnings, best)
  -> Fetch DB fields
  -> Compose answer
  -> Optional LLM rephrase
```

## Key Design: Session Context

When we send prescriptions, we store a structured context in the session:

```
recommendation_context = {
  last_items: [
    { type: "food", id: "food_ginger", reason: "soothes nausea" },
    { type: "product", id: "prod_xyz", reason: "reduces fever" }
  ],
  last_primary: { type: "food", id: "food_ginger" },
  timestamp: "..."
}
```

This allows follow-up questions to resolve "this" or "that" without ambiguity.

## Intent Routing

Supported intents (example mapping):
- why: "Why should I eat this?"
- what_is: "What is this?"
- how_to_use: "How do I use this?"
- warnings: "Any warnings?"
- best: "Which is best?"

Routing uses keyword heuristics first, then optional LLM intent classification if needed.

## Entity Resolution

Priority order:
1. Explicit entity name in the question (exact match).
2. Session context (last primary item).
3. Session context list (last items).
4. Fuzzy match against catalog names/aliases.

If multiple candidates match, ask a clarification question.

## Response Composition (Data-Driven)

Answers must be composed from curated fields only.

Examples:

Food (why)
- Use: foods.benefits, risks, tags, and relationship context.

Product (how to use)
- Use: recommended_dosage, directions, duration_of_use, warnings.

Remedy (why)
- Use: action_type, instructions, warnings, linked_symptoms.

Video (what is)
- Use: title, description, tags, linked health issue/symptom IDs.

Blog (what is)
- Use: title, excerpt, tags, linked health issues.

Doctor (why consult)
- Use: specialty categories, health_issue_ids, languages, consultation modes.

## LLM Usage Policy

Allowed:
- Rephrase and format the structured response.
- Keep tone friendly and short.

Not allowed:
- Adding new medical claims.
- Introducing content not in the database.

## Fallbacks

If no entity can be resolved:
- Ask a clarifying question.
- Provide a list of recent recommendations to choose from.

If LLM fails:
- Return the structured response without rephrasing.

## Acceptance Criteria

- Follow-up question returns an answer based only on DB fields.
- "This/that" references are resolved using session context.
- Clarifying questions are asked when ambiguous.
- No new medical claims are introduced.

## Implementation Status

This feature has been implemented via the **LLM Router System** and **Follow-Up Pipeline**. See:
- [Follow-Up Pipeline](../SYSTEMS/FOLLOWUP-PIPELINE.md) - 4-stage pipeline with entity resolution, route budgets, and citations
- [LLM Router Documentation](../SYSTEMS/LLM-ROUTER.md) - 17 routes for handling follow-up queries
- [Recommendation Builder](../SYSTEMS/RECOMMENDATION-BUILDER.md) - 4-layer structured recommendations
- [Data Relationships](../SYSTEMS/DATA-RELATIONSHIPS.md) - How data flows through the system

## Key Files (Implemented)

- `backend/app/services/chat/followup_pipeline.py` - 4-stage follow-up pipeline with citations
- `backend/app/services/chat/llm_router.py` - Intelligent question routing (17 routes)
- `backend/app/services/chat/recommendation_builder.py` - 4-layer recommendation panel
- `backend/app/services/chat/recommendation_service.py` - Integration point
- `backend/app/services/llm_service.py` - LLM rephrasing
- `backend/app/api/v1/chat.py` - Chat API routes

## Feature Flags

```
USE_LLM_ROUTER=true               # Enable intelligent question routing
USE_FOLLOWUP_PIPELINE=true        # Enable 4-stage pipeline with citations
USE_STRUCTURED_RECOMMENDATIONS=true  # Enable 4-layer recommendations
```

