# Run locally

Requires Python 3.11+ and Node 18+. The default database is now SQLite; Supabase is optional and must be explicitly selected with `DATABASE_BACKEND=supabase`.

```sh
npm run setup:local
```

Setup installs dependencies, creates environment files only if missing, and imports `Data/` without calling OpenAI. Set `OPENAI_API_KEY` in `backend/.env` for AI answers. Then:

```sh
npm run admin:create  # prompts for your email and a new password
npm run dev
```

- Chatbot: http://localhost:8081
- Admin: http://localhost:8080 (use the administrator just created)
- API: http://localhost:8000/docs

Keep the process running. Public users can register through the chatbot; administrators are explicitly allowlisted. Existing cookie sessions, ownership checks, Argon2 passwords, CSRF and rate limiting remain in use. Google login is optional and requires separate Google credentials; email/password works locally.

On the home page, **Get Started** opens chat directly. In the default development + SQLite runtime, the app creates a separate guest session for a browser that is not already signed in. An existing account session is reused. Guest conversations stay associated with that browser's session cookie; clearing cookies, signing out or session expiry loses access to that guest history. Guests can use `/login` to sign in to an existing account, but guest history is not merged into that account. Administrator login remains separate. Set `AUTH_LOCAL_GUEST_ENABLED=false` to disable guest entry; it is always unavailable outside development SQLite mode.

After updating to this version, restart `npm run dev` once so the backend loads the new guest entry endpoint. The landing page now spans the browser width and its hero fills at least the available initial viewport height.

If Get Started reports that direct chat entry is unavailable, stop the existing app process with **Ctrl+C** in its terminal and run **`npm run dev`** again from the project root. A backend started before the guest endpoint was added returns `404 Not Found` even though the current files and settings are correct. The development command now watches `backend/app` and reloads Python changes automatically; an already-running older command needs this one-time restart. Environment-file changes still require a manual restart.

After creating or configuring an administrator, stop an already-running `npm run dev` with Ctrl+C and launch it again so the backend loads the updated allowlist. A successful sign-in followed by “Admin access denied for this user” can occur when the backend still has the earlier configuration. The current seed has 3 health issues, 14 symptoms and 2 products; categories contains 4 records. New condition folders without supplied category assignments are placed in Uncategorized for admin review. Remedies, foods and red flags remain zero because those structured datasets were not supplied.

## Current chat flow

The user's current instructions take precedence over older project specifications. A personal report such as “I have diabetes”, “I have anxiety”, or “I have constipation” starts a single interview of 10–20 total questions. Questions appear one at a time, with progress saved in the existing session answers JSON. Diabetes uses 20 questions, anxiety 17, and a standalone symptom or hypertension currently uses 15. Say `reset` or `restart questionnaire` to start over.

The supplied graph drives condition/symptom checks. The standalone-symptom flow asks about linked diagnoses instead of inferring a disease from a symptom. Anxiety's dedicated question document supplies 11 literal questions. General history prompts collect age, medicines, allergies, relevant pregnancy/breastfeeding information and symptom background; these are authored intake prompts, not claimed to be questions from blank Word sections. The history fields follow standard [NHS appointment preparation](https://www.nhs.uk/nhs-services/hospitals/going-into-hospital/outpatients-and-day-patients/) and [NICE medicine review information](https://www.nice.org.uk/guidance/ng5/resources/the-safe-and-effective-use-of-medicines-medicines-optimisation-pdf-8782666693).

After the age question, condition interviews now ask source-linked symptom questions before the remaining general history. A combined report such as “I have diabetes and constipation” retains diabetes as the primary condition and prioritises checking the named symptom; the initial mention does not automatically confirm it. A positive symptom answer moves an existing duration question forward and names that symptom, keeping the total unchanged. Standalone-symptom interviews ask about duration, frequency, severity and changes early. Only after a reported clinician diagnosis do optional remaining slots become checks for other symptoms connected to that condition. Existing interviews keep the question currently on screen; their unanswered steps are reordered after that answer is accepted.

With an OpenAI key configured, `LLM_GUIDED_QUESTIONS_ENABLED=true` (the default) lets the LLM phrase selected symptom questions using the linked source, primary concern and recent answers. Literal document questions remain unchanged. The model cannot add interview steps, infer diagnoses, validate answers or choose treatment. Wording is cached in the owned session, so invalid answers and reloads do not repeat the request. Missing keys, disabled generation, invalid output and network errors use the source question; failures temporarily pause further wording calls. Set `LLM_GUIDED_QUESTIONS_ENABLED=false` for a fully template-worded interview.

Chat follows each new message or question automatically, including delayed content/layout changes. You can scroll up to read; the next new turn returns to the latest message, and Jump to latest remains available.

Only after all questions are answered does the app display documented options matched to confirmed relationships. Unknown/negative answers are not confirmed symptoms. Original source references remain available. The supplied working copy has symptom-specific lists, but it does not define a validated “two symptoms versus three symptoms” dosing matrix. Draft capsule counts, missing product strengths and reversed BP notation are not converted into individualized prescriptions or automatic dose escalation. The result is explicitly marked for clinician/pharmacist review; prescription-template PDF export is disabled for these unreviewed references.

The questionnaire and source-option lookup work offline without an OpenAI key. Explicit educational questions such as “What is diabetes?” still use OpenAI; without a configured key they show a configuration message instead of a misleading temporary-generation error.

## Documents and retrieval

The importer maps category folders to categories, symptom folders to symptoms, diabetes overviews and supplemental documents to the health issue, diabetes/symptom papers to relationship docs, and baseline ingredient papers to Blood Sugar Balance and its baseline ingredient chunks. The Relaxant paper maps to its product, symptom link and diabetes/symptom ingredient documentation. Original text, tables, headings, hyperlink destinations, file paths and SHA-256 hashes are preserved. HTML is escaped. It never loads sample SQL seeds, executes Word attachments, or fabricates missing questionnaire answers/dosages.

Each imported document section becomes an existing RAG parent chunk; long sections gain overlapping retrieval children. Without embeddings the existing lexical fallback retrieves local source text. With your API key configured, explicitly build the semantic index:

```sh
npm run import:local -- --embed
```

This sends document text to OpenAI's embedding API and incurs API usage. Embeddings persist in SQLite and unchanged chunks are skipped. Query-time hybrid retrieval combines local cosine similarity with lexical ranking; answer generation uses OpenAI. Import and lexical search need no key; AI chat does.

The full source manifest and missing-data report are in `backend/local/import-report.json`. The latest import covers 76 documents and 676 parent/child chunks, including the new hypertension and anxiety folders; temporary Word lock files are skipped. Reimport with `npm run import:local`; unchanged records are skipped. If source files or imported fields were edited, review a dry run and use `--replace-imported` explicitly to overwrite those fields. It does not delete unrelated tables, accounts or chats. Restart the backend after importing to refresh in-memory retrieval caches.

Missing data stays empty: questionnaires, ingredient amounts, verified dosages, doctors, product imagery, food catalog records and red-flag rules. The working copy's unverified recommendation text remains source material, not verified prescription data. Relationship weights use the original database default; they are not clinically calibrated.

## Local state and validation

`backend/local/healer.sqlite3` stores domain records, user accounts, sessions, chat history, caches and vectors; uploads live under `backend/local/uploads`. This directory and environment files are gitignored. Back up the directory with the backend stopped. The adapter stores logical rows as SQLite JSON and implements the query operations this app uses; PostgreSQL migrations, RLS and arbitrary Supabase RPCs are not emulated. API authorization and entity validation remain server-side. This SQLite mode rejects production configuration and is intended for loopback development.

```sh
cd backend
.venv/bin/python -m unittest discover -s tests -v
```

Both frontend builds can be checked from the repository root with `npm run build:chatbot` and `npm run build:admin`.
