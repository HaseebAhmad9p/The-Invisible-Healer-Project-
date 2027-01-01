# State

- Date: 2027-01-01
- Milestone: guided-condition-and-symptom-intake
- Current phase: 15
- Current plan: 15-06 complete; automatic chat following and source-linked contextual symptom questions implemented and verified

## Automatic scrolling and symptom follow-ups

## GitHub test branch publication pending

- User requested pushing the current project to `origin/test` on HaseebAhmad9p/The-Invisible-Healer-Project-.
- Fetched origin; remote test and local main have unrelated histories. Prepared local `test` with a merge retaining the previous test history and the exact current main project snapshot. No force push used; local main is unchanged.
- Local test is checked out. Untracked `Data/` and ignored credentials/runtime files are excluded.
- Two `git push origin test` attempts failed with `Could not resolve host: github.com` from this session. Push is NOT complete. Run `git push origin test` from the project terminal to finish.

## Verified interview implementation

- User requested chat auto-scroll and LLM questions connected to symptoms.
- New/updated turns and questions now follow the bottom through direct container scrolling and resize observation. Manual history reading remains possible; next new turn returns to latest.
- Mixed condition/symptom reports keep the condition. Source-linked symptoms come early; confirmation triggers a named duration follow-up in an existing slot. Symptom-only interviews ask symptom detail early and add related checks only after a reported clinician diagnosis.
- Added default-enabled OpenAI symptom-question wording with source/prior-answer context, session-local cache, output validation and template fallback. Exact document questions and clinical logic remain unchanged. Saved interviews upgrade only unanswered steps after accepting the currently displayed answer.
- All 33 backend tests, frontend build and changed-file lint passed. Official OpenAI synthetic schema/prompt request returned HTTP 200 via curl. SDK access is blocked inside this session and exercised fallback; browser scrolling remains visually unverified.
- Refresh frontend; current backend dev command auto-reloads code. See `phases/15-guided-intake/15-06-SUMMARY.md`.

## Confirmed Get Started runtime blocker

- User screenshot shows guest-entry fallback. Live backend OpenAPI on port 8000 lacks `/api/v1/auth/guest`, and POST returns 404 `Not Found`.
- Current disk configuration is correct: development, SQLite, guest enabled. Existing process predates the endpoint.
- Added automatic app-code reload to the backend development script and an actionable stale-route error. Frontend build and targeted lint passed.
- Sandbox denies starting a local listening socket, so the live backend was not stopped. User must Ctrl+C the running app, run `npm run dev`, then choose Try again. Do not claim live guest recovery until checked after restart.
- See `phases/15-guided-intake/15-05-SUMMARY.md`.

## Live Q&A workspace update

- User supplied the landing preview screenshot and requested matching the real question/answer page.
- Added chat-only dark framed workspace, compact icon rail, history/library drawer, minimal live header, open assistant messages, rectangular user messages/chips and bottom-pinned composer.
- Preserved history actions, account/library routes, citations, message tools and recommendation overlays. Typed/numeric questions keep actual validation; Yes/No/Not sure answers now appear as real quick replies.
- All 23 backend tests, production frontend build and changed-file lint passed. Component render checks covered chronology, disabled controls, accessible labels and escaped message HTML. Browser host is unavailable, so rendered pixels/live clicks remain unverified.
- Restart `npm run dev` for backend quick replies. See `phases/15-guided-intake/15-04-SUMMARY.md`.

## Full-screen page and direct chat entry

- User requested a full-screen landing and Get Started opening the main chat without manual login.
- Removed outer margins/max-width/rails; hero fills at least the available initial viewport.
- Added automatic guest sessions in development SQLite mode with distinct browser identities and existing session/CSRF cookies. Existing account sessions are reused; admin and chat ownership checks remain intact.
- Local settings confirm guest entry enabled. Restart `npm run dev` once to load the backend endpoint.
- All 23 backend tests and chatbot build passed; three guest tests passed again after final origin handling. Changed frontend lint has zero errors and two existing Fast Refresh warnings. Browser visual verification is still unavailable.
- See `phases/15-guided-intake/15-03-SUMMARY.md` for session lifetime and local-only limits.

## Completed landing page design

- User requested matching the Opsyra-copy Framer reference on the public starting page, with Invisible Healer copy and a Get Started CTA.
- Reference: https://framer.com/projects/Opsyra-copy--36Ai3N3q3y1184paNCEU-fvvP1?node=augiA20Il
- User supplied https://www.framer.com/marketplace/templates/opsyra/; inspected its four marketplace screenshots and implemented the design language in `Landing.tsx` and scoped `Landing.css`.
- Gradient CTAs, local SVG horizon, numbered sections, example interview, workflow panels, FAQ, responsive menu and Invisible Healer copy are complete. The later 15-03 update expands the layout to full width and adds direct guest chat entry.
- Production build, targeted lint and component render assertions passed. Browser host unavailable; visual/click checks remain unverified. Full type-check finds existing PrescriptionPreview union errors in unchanged chat/prescription files.
- See `phases/15-guided-intake/15-02-SUMMARY.md` and `docs/landing-page-copy.md`.

## OpenAI configuration update

- Configured the backend OpenAI credential in the ignored local environment file; no secret recorded in tracked files.
- Official OpenAI model-list authentication and a minimal chat completion both returned HTTP 200; configured model is available.
- Python SDK network verification was blocked by this session's network sandbox, so API verification used curl. Restart the running backend to load the new environment setting.

## Latest guided interview change

- User confirmed 10–20 questions total, one at a time, then documented options based on confirmed answers. Current instructions override historical behavior specifications.
- Reports such as I have diabetes/anxiety/constipation start the new interview instead of general Q&A. Diabetes uses 20 questions; anxiety 17; a standalone symptom currently 15.
- Interview state persists in answers JSON and resumes after restart/cache eviction. No preview before completion; unknown answers do not confirm symptoms.
- Source matching follows condition/symptom relationships in both directions. Draft dosing is not converted into individualized prescription rules.
- Added hypertension/anxiety documents discovered during execution: current seed is 76 documents, 3 health issues, 4 categories, 14 symptoms, 2 products, 14 links and 676 chunks.
- API key is absent; intake works offline and general AI Q&A shows a clear configuration message.
- Twenty tests and chatbot production build passed. See phases/15-guided-intake/15-01-SUMMARY.md.

## Latest dashboard verification

- The local administrator is configured; password login verified. Credentials remain outside tracked files.
- Offline data remains 1 health issue, 14 symptoms, 2 products, 3 categories and 440 chunks; repeat import made no changes.
- Running backend predates the admin allowlist and returns 403. Fresh backend verifies dashboard HTTP 200 with correct counts.
- Replaced dashboard's misleading zero-count error fallback with the actual error and Retry action; frontend build passed.
- User should restart their running npm dev process. See 14-02-SUMMARY.md.

## Latest local runtime change

- User requested local operation without Supabase, using supplied Data/ documents and OpenAI only.
- Implemented SQLite persistence and local uploads behind existing backend services; admin dashboard no longer queries Supabase.
- Imported all 66 Word files: 3 categories, 14 symptoms, 1 health issue, 14 relationships, 2 products; 440 retrieval chunks.
- Credentials and generated database remain gitignored; original Data/ files were not modified or committed.
- Ten tests and both frontend builds passed. Live OpenAI calls not tested (key absent).
- Sandbox blocks loopback listening; `npm run dev` must be launched from Terminal.
- Setup, explicit embedding generation, admin provisioning and limitations documented in LOCAL_SETUP.md.
- Full summary: phases/14-local-data/14-01-SUMMARY.md. Earlier phase 13 Supabase migration context below is retained for optional future Supabase mode.

## Latest execution context

- User asked to continue with next tasks after first follow-up backend pass.
- Next tasks executed:
  - chatbot dynamic follow-up chips
  - admin runtime policy controls

## Completed in this execution

### Phase 11 (first pass retained)
- Backend follow-up safety wrapper and session-tracking persistence.
- Migration `026_followup_tracking_and_limits.sql`.

### Phase 12 (new)
- Added structured follow-up suggestions contract:
  - backend `FollowUpResult.followup_suggestions`
  - backend `ChatNormalResponse.followup_suggestions`
  - case flows pass suggestions to API response.
- Chatbot UI now renders clickable suggestion chips on latest assistant follow-up reply.
- Added runtime config system for follow-up policy:
  - migration `027_create_app_runtime_config.sql`
  - service `runtime_config_service.py`
  - admin endpoints:
    - `GET /admin/runtime-config/followup-policy`
    - `PUT /admin/runtime-config/followup-policy`
  - admin settings page (replacing placeholder) to edit follow-up policy controls.

## Verification

- Backend compile:
  - `cd backend && . .venv/bin/activate && python -m compileall app` passed.
- Frontend builds:
  - `npm run build --prefix chatbot-frontend` passed.
  - `npm run build --prefix admin-frontend` passed.
- Runtime spot-check:
  - follow-up suggestion generation confirmed.
  - runtime policy fallback to defaults confirmed when DB read unavailable.

## Security gate status

- No new secret logging added.
- Runtime policy values are sanitized and bounded before use.
- Fallback defaults preserve safe behavior if config store is unavailable.

## New milestone direction

- Add basic chatbot Q&A using RAG over existing admin chunks.
- Do not re-split chunks in phase one; one existing admin chunk becomes one RAG chunk.
- Use an LLM structured intent router for user intent.
- Use embeddings/vector search for retrieval, not intent.
- Remove regex-heavy routing from the main decision path in later plans, while retaining deterministic emergency safety, session continuation, reset, and explicit UI commands.
- Existing guided health issue, symptom, derived health issue, and post-recommendation follow-up flows must remain behaviorally intact until intent-gated routing is added.

## Phase 13 execution status

- 13-01 code/migration artifacts created.
- 13-02 RAG Q&A service implemented:
  - history-aware query rewrite
  - query embeddings
  - hybrid retrieval
  - grounded answer generation
  - citations
- 13-03 LLM intent router implemented before flow dispatch.
- Basic Q&A and guided flows are now split at runtime.
- Product/remedy/food guided handlers were removed; those topics now route through RAG Q&A.
- Guided flow tracks are limited to health issue, derived health issue, and symptom.
- 13-04 chatbot UI CTA/citations implemented.
- Follow-up hardening pass added after user feedback:
  - RAG indexing no longer uses regex cleanup/splitting.
  - Active chatbot/RAG runtime no longer contains regex-based routing/parsing.
  - Legacy route-based follow-up router was removed; post-recommendation follow-up now uses RAG QA.
  - Admin chunks are preserved as parent chunks.
  - Long admin chunks also produce retrieval-only child chunks using document-specific parent/child chunking.
  - Basic QA uses history-aware query rewrite, query planning, multi-query hybrid retrieval, parent collapse, and grounded generation.
  - Intent routing now uses hybrid LLM + RAG retrieval evidence before choosing basic Q&A vs guided flow.
  - Chat sessions persist last intent, confidence, reason, and RAG evidence after migration.
  - Added additive migrations for already-applied DBs:
    - `backend/supabase/migrations/036_rag_parent_child_and_intent.sql`
    - `backend/supabase/migrations-2/011_rag_parent_child_and_intent.sql`
    - `backend/supabase/migrations/037_reload_postgrest_schema.sql`
    - `backend/supabase/migrations-2/012_reload_postgrest_schema.sql`
- Earlier dry-run chunk collection found 196 existing admin chunks; latest dry-run could not reload Supabase datasets because local DNS resolution failed.
- Latest dry-run after parent/child chunking collected 462 chunks.
- Live sync is blocked because Supabase reports `rag_chunks.parent_source_path` does not exist; run/re-run migration 011 and then migration 012 before live embedding sync.
- Verification passed:
  - backend compile
  - chatbot frontend build
  - earlier dry-run chunk sync
- Supabase migration still needs to be applied before live embedding sync and real runtime retrieval.

## Latest guided-flow RAG pass

- Guided health issue, derived health issue, and symptom flows now generate a RAG-grounded recommendation answer at the recommendation transition.
- Guided recommendation RAG uses the structured recommendation panel to build a retrieval query from:
  - flow track
  - primary health issue or symptom
  - confirmed symptoms
  - recommended products, remedies, foods to include, and foods to avoid
  - relevant questionnaire answers and safety notes
- Guided recommendation responses now return RAG citations when retrieval succeeds.
- Post-recommendation follow-up answers now carry RAG citations through `FollowUpResult`.
- Prescription preview text now prepends the stored RAG recommendation summary when available.
- If the user asks an educational/basic question during an active guided flow, the chat API answers it through RAG and keeps the guided flow state unchanged.
- Verification for this pass:
  - `python3 -m compileall backend/app/api/v1/chat.py backend/app/services/chat backend/app/services/rag backend/app/services/llm_service.py backend/app/schemas/admin/runtime.py` passed.
  - `PYTHONPATH=backend python3 -c "import app.main; print('backend import ok')"` passed.
  - `npm run build --prefix chatbot-frontend` passed.
  - Active chatbot/RAG regex search returned no matches.
  - `python3 backend/scripts/sync_rag_chunks.py --dry-run --no-embeddings` collected 462 chunks.
- Remaining blocker:
  - Live Supabase schema still reports `rag_chunks.parent_source_path` missing from the PostgREST schema cache. Run/re-run `backend/supabase/migrations-2/011_rag_parent_child_and_intent.sql` and `backend/supabase/migrations-2/012_reload_postgrest_schema.sql`, then run `python3 backend/scripts/sync_rag_chunks.py --delete-stale`.

## Latest basic-QA retrieval fix

- User reported `what is weight gain` returned the "not enough matching information" fallback even though Weight Gain is a symptom.
- Root cause confirmed:
  - local admin chunk builder contains `symptoms/sym_weight_gain/content` and related Weight Gain chunks.
  - live Supabase `rag_chunks` table currently has `0` rows.
  - live sync is still blocked because `rag_chunks.parent_source_path` is missing from the live PostgREST schema.
- Added local admin-chunk retrieval fallback in `backend/app/services/rag/retrieval.py`.
  - If VectorDB search returns no rows or fails because Supabase RAG schema is not ready, retrieval falls back to the same generated admin chunks.
  - This keeps normal QA, guided-flow recommendation grounding, and post-recommendation follow-up answers working from chunks while live VectorDB migration/sync is pending.
- Verified:
  - local retrieval for `what is weight gain` returns `symptoms/sym_weight_gain/content` as top result.
  - `answer_basic_question("what is weight gain", [])` now returns a real Weight Gain answer with citations.
  - backend compile passed.
  - backend import passed.
  - active chatbot/RAG regex search returned no matches.
