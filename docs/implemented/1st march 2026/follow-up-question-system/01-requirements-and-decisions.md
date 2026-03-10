# Requirements and Locked Decisions

## Input Requirement Set
Follow-Up Question System v1.0 required:
- context-aware follow-up
- no infinite loops
- reduced hallucination risk
- chunked and relevant data usage
- medically calm/professional tone

## User-Locked Decisions Applied
- Clarifying question strategy: enabled.
- Hybrid UX model: backend emits suggested next asks; UI bubbles deferred.
- Depth limit policy: set via `FOLLOWUP_MAX_DEPTH` (default 18).
- Repetition policy: second ask reminder; third+ short answer + link.
- Length policy: `FOLLOWUP_MAX_WORDS` target 300, hard cap 350.
- Migration requirement: implemented.

## First Pass Boundary
Implemented in backend and persistence layer first for lower regression risk and faster quality impact.
