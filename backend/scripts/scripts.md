# Scripts Folder

This folder contains maintenance, migration, and data-export scripts for the backend.

## Main scripts

- `export_supabase_seed_sql.py`: exports current Supabase tables into replayable SQL seed files under `backend/supabase/seed-data`
- `migrate_to_supabase.py`: legacy migration script that moves old JSON data from the `data/` folder into Supabase tables
- `seed_data.py`: legacy file-based seeder that writes JSON entities into the project `data/` folder, not the current Supabase tables

## How this folder works

### Export flow

`export_supabase_seed_sql.py` reads the live database with a service-role client, pulls rows in dependency order, and writes chunked SQL plus manifest files.

### Migration flow

`migrate_to_supabase.py` is a one-time style migration tool for older JSON-based data layouts. It loads entities from `data/`, transforms them, and upserts them into Supabase.

### Legacy seed flow

`seed_data.py` is older bootstrap tooling for generating JSON data files in the local `data/` directory. It is useful for historical data generation, but it is not the same as the newer Supabase SQL seed pipeline.

This folder is for operational data tooling rather than live request handling.
