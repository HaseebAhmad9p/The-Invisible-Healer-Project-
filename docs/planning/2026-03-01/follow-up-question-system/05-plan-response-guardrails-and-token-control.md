# GSD Plan 05 - Response Guardrails and Token Control

## Objective
Reduce hallucination and token cost while maintaining quality.

## Tasks
1. Add final response post-processing wrapper.
2. Enforce response word limits (target <=300, hard <=350).
3. Inject structured follow-up suggestions (hybrid UX support from backend side).

## Success Criteria
- Responses stay within word constraints.
- Low-signal fallback text is replaced by clarifying guidance.
- Follow-up responses remain actionable and concise.
