# GSD Plan 14 - Routing Accuracy Remediation (Post V3 Audit)

## Objective
Improve follow-up answer accuracy by fixing wrong intent routing and removing premature depth blocking for QA runs.

## Inputs
- Baseline evidence: `backend/followup_test_run_2026-03-01-v3.json`
- Audit doc: `docs/implemented/1st march 2026/follow-up-question-system/14-v3-qa-baseline-and-remediation-plan.md`

## Problems to Solve
1. Risk questions can return weak fallback (`No specific warning signs...`).
2. Diet-vs-medication questions route incorrectly.
3. Progression questions route incorrectly.
4. Product side-effect questions can miss product context.
5. Depth `18` blocks 12/30 questions in long follow-up sessions.

## Tasks
1. Raise runtime default follow-up depth (DB + code fallback) for current QA target (`>=40`).
2. Add intent handlers for:
- diet vs medication
- symptom progression over time
- urgent sugar events (shaky/dizzy/high sugar)
3. Improve product-context continuation for warning/side-effect asks using `last_mentioned_product`.
4. Re-run one-by-one 30-question test and compare v3 vs v4 metrics.
5. Document exact deltas in implementation docs.

## Success Criteria
- Clarifier fallback remains `0`.
- Depth-blocked questions reduce from `12` to `0` (for 30-question run).
- Wrong answers reduce from `6` to lower value in v4.
- New evidence JSON and comparison summary are recorded.
