# GSD Plan 02 - Intent, Relevance, Clarifier

## Objective
Add a classification and relevance layer before final answer formatting, with safe clarifying fallback.

## Tasks
1. Classify user follow-up into practical intent buckets.
2. Detect if question is relevant to current session context.
3. If vague/ambiguous, return a clarifying prompt with concrete suggested follow-up asks.

## Success Criteria
- Intent value is captured in session for each follow-up turn.
- Vague questions no longer produce low-signal generic replies.
- Clarifying prompt proposes actionable options based on session context.
