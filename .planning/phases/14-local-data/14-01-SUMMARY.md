# Local data runtime completed

## Result
- Default SQLite backend persists all app logical tables, users, session cookies, chat history, runtime config, caches and RAG vectors. Optional Supabase remains explicitly selectable.
- Imported all 66 supplied DOCX files into 3 categories, 14 symptoms, 1 health issue, 14 disease/symptom relationships and 2 educational product records (Blood Sugar Balance and Relaxant).
- Built 440 parent/child retrieval chunks. Full per-file provenance and gaps are recorded in the gitignored `backend/local/import-report.json`.
- Admin dashboard now uses authenticated backend data. Local image storage, upload CSRF headers, loopback Vite proxies, safe administrator provisioning and repeatable setup are included.

## Validation
- 10 unittest checks passed: persistence, projections/filtering/upserts, transaction rollback/uniqueness, SQL identifier/value safety, private-vector filtering, incremental embedding cache invalidation, complete document accounting, repeatable import, authorization/CSRF/session ownership, local image boundaries, and QA context/citations with a mocked OpenAI response.
- Both Vite production builds passed. Existing bundle-size/Browserslist warnings remain.
- Repeat import skipped all 34 unchanged domain rows and all 440 unchanged chunks.
- Combined `npm run dev` reached successful backend application startup. This execution sandbox rejects loopback port binding (`EPERM` on 8000/8080/8081), so no running browser service or live browser verification is claimed.
- Live OpenAI calls/semantic embedding generation were not run: no key is configured. Existing lexical retrieval was exercised against imported content; embedding SDK interactions were mocked in tests.

## Corrections discovered during execution
- Fixed child chunking that could discard short trailing text/boundary words.
- Fixed relative default frontend API URLs and removed dashboard's direct Supabase request.
- Invalidated lexical caches on admin writes and old vectors on changed, unembedded documents.
- Prevented unrelated lexical results receiving a nonzero score merely for being entity chunks.
- Closed SQLite connections explicitly; Python 3.14 exposed resource warnings during initial verification.

## Security gate
- No hardcoded/default admin password; administrator provisioning prompts locally and records allowlists.
- Existing Argon2 hashes, opaque hashed session tokens, backend admin allowlist, owner checks, CSRF and rate limits retained and tested.
- DOCX XML is size-bounded and data-only; embedded files/macros are not executed; rendered text is escaped.
- SQLite identifiers are validated and values bound. Local image paths/types/signatures are constrained.
- Local database/files and secret environment files are ignored. Local mode rejects production configuration.
- Missing clinical data remains missing: blank questionnaires, unknown ingredient amounts/dosage, no invented doctors or food catalog. Draft recommendation text is kept as source material with explicit generation safeguards.

## Next local actions
Set OPENAI_API_KEY in backend/.env; optionally run `npm run import:local -- --embed`. Provision an admin with `npm run admin:create`, then run `npm run dev` from an unrestricted Terminal. See LOCAL_SETUP.md.

## Commits
- dc72ffee: SQLite persistence/retrieval and local files.
- 7bf0e7ff: document import and chunking.
- 643f9df5: local frontend/admin/setup and verification.

Original user-supplied Data/ files remain untouched and untracked; generated runtime state stays local.
