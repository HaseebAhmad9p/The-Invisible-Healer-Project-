# Live API One-by-One Verification (2026-03-01)

## Objective
Run the backend as a real API session and verify follow-up behavior one-by-one after prescription flow.

## Test Protocol Used
1. Start backend locally (`uvicorn app.main:app`).
2. Create fresh auth user via `POST /api/v1/auth/register`.
3. Start Case 1 chat with: `I have type 2 diabetes.`
4. Answer symptom questionnaire one by one:
- first 7 questions: `yes`
- remaining questions until recommendation trigger: `no`
5. After recommendation trigger, ask 30 follow-up questions one by one (your 10 + 20 additional).
6. Save full transcripts to JSON evidence files.

## Evidence Files
- `backend/followup_test_run_2026-03-01.json` (initial run; rate-limit impacted)
- `backend/followup_test_run_2026-03-01-v2.json` (one-by-one; pre-fix baseline)
- `backend/followup_test_run_2026-03-01-v3.json` (one-by-one; after backend fixes)

## Scenario Snapshot (v3)
- Session id: `73fb9983-38b2-4fe9-ba4a-4b64784084b6`
- Question turns before recommendations: `14`
- Yes answers in questionnaire: `7`
- Follow-up questions executed: `30`
- HTTP status: all `200`

## Before vs After (Key Result)
- v2 (before fixes): clarifier fallback count = `5`
- v3 (after fixes): clarifier fallback count = `0`

This confirms the hybrid behavior improved: freeform follow-up asks no longer collapse to repeated `I need one specific target` for these tested prompts.

## Your 10 Follow-Up Questions (v3 Outcome)
1. `Why do I have type 2 diabetes? Did I do something wrong?`
- Actual: detailed condition explanation.
- Expected: acceptable.

2. `Why are my hands and feet feeling numb sometimes?`
- Actual: symptom-condition relationship explanation.
- Expected: acceptable.

3. `Is it dangerous if my blood sugar goes high for a few hours?`
- Actual: `No specific warning signs noted for this condition.`
- Should improve to: practical risk guidance even if no red-flag rows are configured.

4. `How long will it take before I start feeling better if I follow these recommendations?`
- Actual: timeline response (days to weeks) without clarifier fallback.
- Expected: acceptable.

5. `Can type 2 diabetes be completely cured?`
- Actual: condition overview response.
- Expected: acceptable.

6. `Why do I feel tired all the time even if I sleep properly?`
- Actual: clinical recap response.
- Should improve to: symptom-specific fatigue explanation first.

7. `What happens inside my body when my blood sugar increases?`
- Actual: detailed mechanism-style response.
- Expected: acceptable.

8. `If I control my diet, will I still need medication?`
- Actual: remedy disambiguation list.
- Should improve to: direct medication-vs-lifestyle guidance.

9. `Are my symptoms going to get worse over time?`
- Actual: confirmed symptoms list.
- Should improve to: progression-risk/timeline answer.

10. `What should I do if I suddenly feel shaky or dizzy?`
- Actual: `No specific warning signs noted for this condition.`
- Should improve to: immediate safety action guidance.

## Additional Behavioral Findings
- Product-pronoun follow-up improved:
  - `What time of day should I take it?` now returns product detail instead of clarifier fallback.
  - `How many days should I continue this routine?` now returns dosage/duration info.
- Soft-close behavior triggers at follow-up depth `18` (configured default), then returns consultation CTA for remaining asks.
- Response-length guardrail held: no response exceeded 300 words in this run.

## Code Changes Applied for This Pass
1. Implemented missing LLM-router fetchers that were raising `NotImplementedError`:
- `_fetch_product_symptom_relationship`
- `_fetch_remedy_disease_relationship`
- `_fetch_remedy_symptom_relationship`
- `_fetch_remedy_details`
- `_fetch_symptom_overview`
- `_fetch_confirmed_symptoms`
- `_fetch_red_flags`

File:
- `backend/app/services/chat/llm_router/fetchers.py`

2. Expanded follow-up intent/relevance and fallback handling:
- Added timeline intent detection.
- Expanded risk intent detector (`shaky`, `dizzy`, low/high sugar terms).
- Added product-pronoun context handling (`take it`, `time of day`, `continue routine`).
- Added timeline response branch in regex fallback path.

File:
- `backend/app/services/chat/post_recomendation_service.py`

## Remaining Gaps for Next Pass
1. Add structured risk fallback text for high/low sugar events when red-flag table has no configured entries.
2. Add explicit intent route for `diet control vs medication` decision guidance.
3. Add progression intent route for `will symptoms worsen over time`.
4. Decide whether soft-close should be strict stop or allow high-priority safety questions after depth limit.
