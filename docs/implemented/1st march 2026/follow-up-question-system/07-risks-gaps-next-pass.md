# Risks, Gaps, and Next Pass

## Remaining Gaps
- Dynamic chat bubbles are backend-text only in this pass; no dedicated UI chips yet.
- Admin policy controls are not yet exposed.
- Intent classification is deterministic/rule-first; LLM intent-classifier stage can be added later.

## Risks
- Over-aggressive trimming can remove helpful detail in edge cases.
- Repeat matching via normalization/Jaccard may miss some semantic paraphrases.

## Next Pass Plans
1. Implement chatbot UI chips and click-to-send dynamic suggestions.
2. Add admin-configurable follow-up policy values.
3. Add automated tests around repeat/depth/clarify policies.
