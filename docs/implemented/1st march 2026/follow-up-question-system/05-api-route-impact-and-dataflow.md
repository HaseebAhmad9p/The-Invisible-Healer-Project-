# API/Dataflow Impact

## Public API Contract
No external API contract change was required for this first pass.

## Internal Flow Impact
`POST /api/v1/chat/message` -> case flow handler -> `handle_follow_up_question` now executes guardrail wrapper before/after core routing.

## Dataflow Additions
- session write path now includes follow-up tracking fields.
- session restore path reconstructs follow-up policy state.
- LLM route selection now stores `followup_last_route` for continuity and diagnostics.
