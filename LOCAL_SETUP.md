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

After creating or configuring an administrator, stop an already-running `npm run dev` with Ctrl+C and launch it again so the backend loads the updated allowlist. A successful sign-in followed by “Admin access denied for this user” can occur when the backend still has the earlier configuration. The seeded dashboard should show 1 health issue, 14 symptoms and 2 products; categories contains 3 records. Remedies, foods and red flags remain zero because those structured datasets were not supplied.

## Documents and retrieval

The importer maps category folders to categories, symptom folders to symptoms, diabetes overviews and supplemental documents to the health issue, diabetes/symptom papers to relationship docs, and baseline ingredient papers to Blood Sugar Balance and its baseline ingredient chunks. The Relaxant paper maps to its product, symptom link and diabetes/symptom ingredient documentation. Original text, tables, headings, hyperlink destinations, file paths and SHA-256 hashes are preserved. HTML is escaped. It never loads sample SQL seeds, executes Word attachments, or fabricates missing questionnaire answers/dosages.

Each imported document section becomes an existing RAG parent chunk; long sections gain overlapping retrieval children. Without embeddings the existing lexical fallback retrieves local source text. With your API key configured, explicitly build the semantic index:

```sh
npm run import:local -- --embed
```

This sends document text to OpenAI's embedding API and incurs API usage. Embeddings persist in SQLite and unchanged chunks are skipped. Query-time hybrid retrieval combines local cosine similarity with lexical ranking; answer generation uses OpenAI. Import and lexical search need no key; AI chat does.

The full source manifest and missing-data report are in `backend/local/import-report.json`. Reimport with `npm run import:local`; unchanged records are skipped. If source files or imported fields were edited, review a dry run and use `--replace-imported` explicitly to overwrite those fields. It does not delete unrelated tables, accounts or chats. Restart the backend after importing to refresh in-memory retrieval caches.

Missing data stays empty: questionnaires, ingredient amounts, verified dosages, doctors, product imagery, food catalog records and red-flag rules. The working copy's unverified recommendation text remains source material, not verified prescription data. Relationship weights use the original database default; they are not clinically calibrated.

## Local state and validation

`backend/local/healer.sqlite3` stores domain records, user accounts, sessions, chat history, caches and vectors; uploads live under `backend/local/uploads`. This directory and environment files are gitignored. Back up the directory with the backend stopped. The adapter stores logical rows as SQLite JSON and implements the query operations this app uses; PostgreSQL migrations, RLS and arbitrary Supabase RPCs are not emulated. API authorization and entity validation remain server-side. This SQLite mode rejects production configuration and is intended for loopback development.

```sh
cd backend
.venv/bin/python -m unittest discover -s tests -v
```

Both frontend builds can be checked from the repository root with `npm run build:chatbot` and `npm run build:admin`.
