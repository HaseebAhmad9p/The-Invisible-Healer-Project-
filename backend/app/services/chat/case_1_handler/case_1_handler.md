# Case 1 Handler Folder

This folder contains the track-specific handlers used for the main case_1 chat flow.

## Main files

- `health_issue_flow.py`: question flow and recommendation logic when the conversation starts from a health issue
- `symptom_flow.py`: symptom-first flow with option queues, qualifiers, and recommendation generation
- `derived_health_issue_flow.py`: builds a derived health issue from a matched symptom and seeds the session
- `doc_solver.py`: utility for choosing and trimming knowledge text snippets

## How this folder works

1. `flow_dispatcher.py` chooses a case_1 track.
2. The matching handler reads from orchestrator datasets.
3. The handler updates session state, asks questions, and decides next steps.
4. For health issue or symptom flows, recommendation builders are used near the end.
5. Product, remedy, and food questions are not guided tracks anymore; they are answered through the RAG basic-QA path.

## Main design idea

Each file owns one guided conversational track so the branching logic stays isolated instead of being mixed into one giant handler.
