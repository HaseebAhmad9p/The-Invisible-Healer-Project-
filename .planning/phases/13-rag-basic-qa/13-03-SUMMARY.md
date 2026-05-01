# 13-03 SUMMARY - Intent Router Before Flow Dispatcher

## Completed

- Added LLM intent router before the legacy dispatcher.
- Intent router now uses RAG retrieval evidence before LLM classification, so routing is hybrid:
  - vector/full-text evidence from admin chunks
  - LLM intent classification
  - existing guided-flow continuation rules
- Runtime split is now:
  - `basic_qa` -> RAG answer path
  - guided health issue / derived health issue / symptom intent -> existing guided flows
  - active guided sessions -> continue existing flow
  - post-recommendation state -> existing follow-up handling
- Removed regex-heavy product/remedy/food routing from the main decision path.
- Deleted old product/remedy/food guided handler files.
- Session persistence now only allows guided tracks:
  - `health_issue`
  - `derived_health_issue`
  - `symptom`
- Chat sessions now store last intent, confidence, reason, and retrieval evidence after DB migration.

## Verification

- Backend compile passed.
- Source search confirms no product/remedy/food guided track dispatch remains.

## Remaining External Step

- Validate real intent behavior after the migration and embedding sync are applied.
