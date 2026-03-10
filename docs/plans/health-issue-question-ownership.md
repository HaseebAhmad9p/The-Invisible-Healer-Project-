# Health-Issue Question Ownership

## Goal
Move intake questions out of `symptoms` and make them owned by `health_issue <-> symptom` links (`disease_symptoms`).

## Implemented Data Model
- `disease_symptoms.questions` is the source of intake questions.
- `symptoms.questions` is no longer used by chat/admin symptom editing flows.
- Each embedded question can now define branch actions:
  - `on_yes`
  - `on_no`
- Branch actions support:
  - adding products (+ optional dosage + reason),
  - continue/stop question flow (`ask_next`, `stop_questions`),
  - jumping to another question (`next_question_id`).

## Backend Changes
- Added `questions` to `DiseaseSymptomLinkInput` in `backend/app/schemas/admin.py`.
- Removed symptom-level question field from `SymptomPayload` schema.
- `HealthIssueService.get_symptoms()` now injects link-level `questions` for each symptom.
- Chat intake uses health-issue link questions:
  - Case 1 (`handle_case1`) via `health_issue_service.get_symptoms()`.
  - Generic `/chat/message` flow now enriches matched symptoms with link questions from inferred health issue.
- LLM cache prewarm now pre-caches follow-up question phrasing from `disease_symptoms.questions` (not `symptoms.questions`).
- Session restore prioritizes health-issue-linked symptom data so question context survives reload.
- Case-1 intake question engine now executes yes/no branch actions:
  - stores selected products from question outcomes in session (`question_product_decisions`),
  - records decision trace (`question_decision_trace`),
  - supports skip/stop/jump flow per question branch.
- Recommendation merge now includes question-selected products:
  - overlap is resolved by choosing the higher dosage,
  - product context keeps symptom labels so UI can render `(for symptom X)` style tags.

## Question Outcome Matrix (Tracked)
- Per question answer (`yes` or `no`), branch actions can:
  - add products with dosage + reason,
  - add no products,
  - continue to next question,
  - stop asking more questions for that symptom (or jump via `next_question_id`).
- Overlap rule is global across all routes (baseline, symptom links, question branches):
  - if the same product appears multiple times, keep the higher dosage.
- Output keeps context:
  - symptom labels for each selected product (e.g., `(for symptom 1)`, `(for symptom 2)`),
  - reason text that explains why the product was selected.

## Admin Changes
- Symptoms page no longer creates/edits embedded questions.
- Health Issues page now has per-related-symptom question management:
  - `Questions (N)` button on each related symptom row.
  - Dialog to add/edit/remove ordered questions for that health-issue symptom link.
- Health issue payload mapping includes link questions in both edit/save and content-editor save paths.
- Health Issues page now supports "Use Symptom As Health Issue Template":
  - Copy symptom overview/category/aliases/content.
  - Copy symptom linked products/remedies into baseline products/remedies/docs.
  - Treat imported symptom as health issue context by default (it is not auto-added as its own related symptom row).
  - Related symptoms are optional and can be added manually.

## Migration
- Added SQL migration: `backend/supabase/migrations/016_add_disease_symptom_questions.sql`
  - Adds `disease_symptoms.questions JSONB DEFAULT '[]'`.
  - Bootstraps link questions by copying existing `symptoms.questions` where link questions are empty.
  - Bootstrap copy is guarded: if `symptoms.questions` does not exist, migration still succeeds.

## Notes
- Existing symptom-level question data is preserved in DB for safety, but no longer used in active intake logic.
- Question behavior is now health-issue-contextual by design.
- For overlapping recommendations coming from multiple routes (baseline, symptom links, question branches), dosage is resolved to the highest numeric dosage.
