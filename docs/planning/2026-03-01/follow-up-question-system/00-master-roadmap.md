# Follow-Up Question System Roadmap (GSD Split)

## Objective
Implement a production-safe follow-up system for The Invisible Healer that is context-aware, grounded in structured data, low-hallucination, and token-efficient.

## User Decisions (Locked for This Pass)
1. Delivery path: maximum implementation, low risk, first pass can be backend-first.
2. Clarifying strategy: ask clarifying questions when query is vague.
3. UX model: hybrid model is preferred (suggested bubbles + freeform).
4. Session expansion: store richer follow-up state in session.
5. Depth policy: allow long follow-up (15-20 range), then soft-close to consultation.
6. Repetition policy: do not block repeats; second answer references prior answer; third+ becomes short answer + link.
7. Hallucination policy: choose mechanisms that reduce hallucination risk.
8. Data policy: always add DB migrations for new persisted behavior.
9. Response length policy: target 200-300 words, do not exceed 350 words.
10. Testing policy: maximum practical test/verification scope for current pass.
11. Domain planning policy: produce full domain tree.

## GSD Plan Split
- `01-plan-session-tracking.md`
- `02-plan-intent-relevance-clarifier.md`
- `03-plan-depth-and-soft-close.md`
- `04-plan-repeat-detection-and-link-escalation.md`
- `05-plan-response-guardrails-and-token-control.md`
- `06-plan-db-migrations-and-persistence.md`
- `07-plan-tests-and-verification.md`
- `08-plan-chat-ui-bubbles-dynamic.md` (next pass)
- `09-plan-admin-config-surface.md` (next pass)
- `10-full-domain-tree.md`

## First Implementation Pass Scope
- Included now: backend follow-up core, session persistence, migration, verification, implementation docs.
- Deferred to next pass: chatbot bubble components, admin runtime controls for follow-up policy.

## Success Criteria
- Follow-up logic is safer, more structured, and persistence-backed.
- No compile/runtime regression in backend service layer.
- Documentation added in `docs/implemented/1st march 2026`.
