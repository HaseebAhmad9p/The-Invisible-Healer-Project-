# Architecture Changes

## Before
Follow-up handling existed but lacked a robust supervisory layer for depth, repeats, and vague-query controls.

## After
A wrapper now surrounds the core follow-up handler:
1. Initialize follow-up session state.
2. Check reset/closed/depth limits.
3. Classify intent and relevance.
4. Handle vague query with clarifying prompt.
5. Execute core route logic.
6. Apply repeat policy and response-length guardrail.
7. Persist session tracking fields.

## New Session Submodel
- `followup_turn_count`
- `followup_question_log`
- `followup_repeat_map`
- `followup_last_intent`
- `followup_last_route`
- `followup_closed`
