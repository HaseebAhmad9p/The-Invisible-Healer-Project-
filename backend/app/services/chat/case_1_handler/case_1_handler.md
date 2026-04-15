# Case 1 Handler Folder

This folder contains the track-specific handlers used for the main case_1 chat flow.

## Main files

- `health_issue_flow.py`: question flow and recommendation logic when the conversation starts from a health issue
- `symptom_flow.py`: symptom-first flow with option queues, qualifiers, and recommendation generation
- `derived_health_issue_flow.py`: builds a derived health issue from a matched symptom and seeds the session
- `product_flow.py`: information flow for product questions
- `remedy_flow.py`: information flow for remedy questions
- `food_flow.py`: information flow for food questions
- `doc_solver.py`: utility for choosing and trimming knowledge text snippets

## How this folder works

1. `flow_dispatcher.py` chooses a case_1 track.
2. The matching handler reads from orchestrator datasets.
3. The handler updates session state, asks questions, and decides next steps.
4. For health issue or symptom flows, recommendation builders are used near the end.
5. For product, remedy, and food flows, answers are usually generated from DB-backed context with optional LLM help.

## Main design idea

Each file owns one conversational track so the branching logic stays isolated instead of being mixed into one giant handler.
