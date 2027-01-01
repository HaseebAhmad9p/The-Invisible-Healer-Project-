# Guided intake completed

## Current instruction
The user confirmed 10–20 questions TOTAL, asked one at a time, for either a reported disease or symptom. Use the supplied Data graph and current instructions; older project documents are historical behavior specifications.

## Result
- Personal reports and bare known entity names start intake; explicit educational questions remain Q&A.
- Diabetes: 20 total questions (6 general-history prompts and 14 source-linked symptom checks).
- Anxiety: 17 questions including 11 literal questions from its dedicated source document.
- Standalone symptoms and the current hypertension dataset: 15 questions. Symptom-to-disease links ask whether that diagnosis was actually made, rather than inferring a disease.
- Answers, plan, source references and progress persist in existing answers JSON, with the same session ownership/auth/CSRF checks.
- Invalid numeric/yes-no answers do not advance; unknown answers are not confirmed symptoms. Preview remains blocked until completion. Reset is supported.
- Confirmed relationships select different documented options. Original draft dosage text is not turned into individualized prescriptions, a highest-dose rule or an invented symptom-count dosing matrix.
- Results are labeled for clinician/pharmacist review, and unreviewed options cannot be exported using the prescription PDF template.
- Questionnaire collection and source matching work without OpenAI. General AI Q&A now clearly reports missing configuration rather than asking users to retry a permanent missing-key error.

## Data update discovered during execution
The Data folder gained hypertension and anxiety files during the task. The importer previously handled only the diabetes folder and correctly failed coverage validation rather than dropping new files. It now imports additional condition folders, their documents, source questions and contextual option references. A temporary Word lock file is ignored.

Current local import: 76 usable DOCX files, 3 health issues, 14 symptoms, 2 products, 14 diabetes/symptom relationships, 4 categories and 676 RAG chunks. New conditions without an explicit category assignment are grouped under Uncategorized for admin review. The hypertension question sheet contains reversed BP notation; numerical treatment branches were not activated.

## Validation
- 20 tests passed, including authenticated API start -> all 20 answers -> preview completion, mid-interview cache eviction/database reload, negative/unknown responses, condition-context gating for symptom options, different confirmed-symptom option sets, no dose escalation, safety interruption and clear missing-key behavior.
- Chatbot production build and whitespace check passed. Existing bundle-size/Browserslist warnings remain.
- No live OpenAI calls claimed: API key remains absent. Tests use deterministic local logic and mocked AI for existing Q&A checks.
- Running browser service must be restarted to load new backend code and imported dataset caches.

## Security gate
No authentication or authorization bypass; no new anonymous endpoint. Bounded question lists and answer sizes reuse existing rate limiting. Urgent personal reports interrupt intake. General questions are distinguished from document questions. Clinical source uncertainties are surfaced; unreviewed dose prose is not prescribed. Source and patient runtime data/credentials stay outside tracked metadata.

## Commits
- 88acb0e7: bounded persisted intake and additional condition import.
- 2b8780d4: report routing, completion gating, review labeling and OpenAI configuration feedback.
- 52145016: verification and setup notes.

## Deferred
Explicit answer correction/rewind and idempotent regenerate/edit-last handling; use restart questionnaire meanwhile. Clinical validation of product strengths, BP notation and conditional dose rules remains separate from source ingestion.
