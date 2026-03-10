# Verification Evidence

## Compile Verification
Command:
```bash
cd backend && . .venv/bin/activate && python -m compileall app
```
Result: passed.

## Targeted Runtime Checks
Executed lightweight runtime checks for:
1. vague query -> clarifying response
2. repeated query -> "As mentioned earlier" framing
3. closed/depth reached -> consultation-oriented soft-close response

Result: expected behavior observed in all checks.

## Live One-by-One API Check (Added)
- Evidence file: `backend/followup_test_run_2026-03-01-v3.json`
- Session profile:
  - Case 1 (Diabetes Type 2)
  - symptom questionnaire: 7 yes, remaining no
  - follow-up questions asked one-by-one: 30
- Result summary:
  - HTTP responses: all 200
  - Clarifier fallback (`I need one specific target`): 0 in v3
  - Depth soft-close activated at follow-up count 18 (expected with current policy default)

## Live One-by-One API Check (Post-Fix v4)
- Evidence file: `backend/followup_test_run_2026-03-01-v4.json`
- Result summary:
  - HTTP responses: all 200
  - Depth soft-close activations in 30-question run: 0 (max_depth raised to 40)
  - Clarifier fallback count: 1 (remaining routing gap on walking question)
  - Wrong answers reduced vs v3 baseline; detailed scoring in `15-v4-post-fix-accuracy-audit.md`

## Remaining Test Gap
No dedicated automated test suite was found in repository for backend services; next pass should add pytest coverage for follow-up policy functions.
