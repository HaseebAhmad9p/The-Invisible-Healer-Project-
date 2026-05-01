# Supabase Seed Data Snapshot

This folder stores replayable SQL snapshots of current Supabase `public` table data.
These snapshots include real chat/auth data, so treat them as sensitive.

## Files

- `chunks/*.sql`: One file per table, dependency-ordered.
- `seed_full.sql`: Combined idempotent upsert seed file.
- `seed_reset_then_full.sql`: Truncate all seeded tables, then re-seed.
- `manifest.json`: Export metadata (table counts, row counts, timestamp).

## Generate / Refresh Snapshot

Run from project root:

```bash
python backend/scripts/export_supabase_seed_sql.py
```

Optional (exclude short-lived auth/cache rows):

```bash
python backend/scripts/export_supabase_seed_sql.py --exclude-volatile
```

## Requirements

- `backend/.env` (or `backend/env.development`) must contain:
  - `SUPABASE_URL`
  - `SUPABASE_KEY` (service_role key) or `SUPABASE_SERVICE_ROLE_KEY`

## Restore

- Safe upsert restore: run `seed_full.sql`.
- Full reset + restore: run `seed_reset_then_full.sql`.

You can run these SQL files in Supabase SQL Editor or through your deployment pipeline.

## Security Notes

- Do not share these files publicly.
- If committing to git, use a private repository only.
- Rotate credentials if seed files are exposed accidentally.
