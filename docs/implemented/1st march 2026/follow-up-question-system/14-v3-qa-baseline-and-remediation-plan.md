# V3 Q/A Baseline and Remediation Plan

## What We Gave
- Session flow: Case 1 (`I have type 2 diabetes`)
- Questionnaire answers: first `7` as `yes`, remaining as `no`
- Follow-up questions asked one-by-one: `30`
- Source evidence: `backend/followup_test_run_2026-03-01-v3.json`

## What We Get
- Follow-up hard/soft close policy active at depth `18` (from `followup_policy.max_depth`)
- API status for follow-up calls: all `200`
- Clarifier-loop fallback: `0` (improved from v2)

## What We Got (Scoring)
Across all 30 follow-up questions:
- `OK`: 7
- `Partial`: 5
- `Wrong`: 6
- `Blocked by depth limit`: 12

Before depth limit (first 18 only):
- `OK`: 7/18
- `Partial`: 5/18
- `Wrong`: 6/18

## Question -> Answer -> Verdict
1. Why do I have type 2 diabetes? Did I do something wrong?
- Got: deep condition explanation.
- Verdict: `OK`

2. Why are my hands and feet feeling numb sometimes?
- Got: symptom relationship answer using `Cold hands and feet` mapping.
- Verdict: `Partial` (near match but not exact numbness framing)

3. Is it dangerous if my blood sugar goes high for a few hours?
- Got: `No specific warning signs noted for this condition.`
- Verdict: `Wrong`

4. How long will it take before I start feeling better if I follow these recommendations?
- Got: timeline guidance (days to weeks).
- Verdict: `OK`

5. Can type 2 diabetes be completely cured?
- Got: condition overview.
- Verdict: `OK`

6. Why do I feel tired all the time even if I sleep properly?
- Got: generic clinical recap.
- Verdict: `Partial`

7. What happens inside my body when my blood sugar increases?
- Got: detailed mechanism-style overview.
- Verdict: `OK`

8. If I control my diet, will I still need medication?
- Got: remedy disambiguation list.
- Verdict: `Wrong`

9. Are my symptoms going to get worse over time?
- Got: confirmed symptoms list.
- Verdict: `Wrong`

10. What should I do if I suddenly feel shaky or dizzy?
- Got: `No specific warning signs noted for this condition.`
- Verdict: `Wrong`

11. What were my symptoms again?
- Got: confirmed symptoms list.
- Verdict: `OK`

12. Can you summarize my condition in simple words?
- Got: long condition overview.
- Verdict: `Partial`

13. Which product helps the numbness most?
- Got: multi-product disambiguation list for neuropathy.
- Verdict: `Partial`

14. How does the main product work inside my body?
- Got: product-condition mechanism answer.
- Verdict: `OK`

15. Can I take this product with food?
- Got: product dosage/details, not direct with-food safety answer.
- Verdict: `Partial`

16. What time of day should I take it?
- Got: product directions unavailable + library link.
- Verdict: `Wrong`

17. What side effects should I watch for?
- Got: condition red-flag style fallback.
- Verdict: `Wrong`

18. How many days should I continue this routine?
- Got: dosage + duration from product details.
- Verdict: `OK`

19. What happens if I miss one dose?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

20. Which remedy is best for daily use?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

21. Can you explain the remedy step by step?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

22. What foods should I strictly avoid?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

23. What foods should I include daily?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

24. Can I eat fruit if I have diabetes type 2?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

25. Can stress make this condition worse?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

26. Can sleep quality affect my sugar levels?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

27. Should I start walking daily?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

28. How soon should I book a doctor consultation?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

29. Is this an emergency right now?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

30. What are the red flags for this condition?
- Got: depth-limit soft close.
- Verdict: `Blocked by depth limit`

## Why Wrong Answers Happened
1. Risk questions relied on red-flag dataset presence; when empty, response quality degraded.
2. Diet vs medication intent had no dedicated route/handler, so it drifted into remedy logic.
3. Progression intent (`will it get worse`) had no dedicated progression branch.
4. Side-effects asks without explicit product name sometimes routed to condition red-flags.
5. Depth cap (`18`) cut off the last 12 questions, reducing effective measured accuracy.

## How We Are Going To Fix It
1. Increase follow-up depth policy from `18` to at least `40` for this QA mode.
2. Add explicit intent branch for diet-vs-medication questions.
3. Add explicit progression intent branch.
4. Improve risk fallback messaging for high/low sugar and dizzy/shaky urgent actions.
5. Prioritize last-mentioned product for warning/side-effect/detail follow-ups.
6. Re-run the same 30-question one-by-one script and compare metrics.
