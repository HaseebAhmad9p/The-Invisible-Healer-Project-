# GSD Plan 11 - Chat Response Suggestions Contract

## Objective
Expose structured follow-up suggestions in API responses so chatbot UI can render dynamic follow-up chips.

## Tasks
1. Extend backend response models with `followup_suggestions`.
2. Return suggestions from follow-up handler and case handlers.
3. Keep response backward-compatible for clients that ignore this field.

## Success Criteria
- `mode=normal` responses can include structured suggestion strings.
- No break in existing message rendering.
