# Validators Folder

This folder contains admin-side referential integrity and cleanup logic.

## Main file

- `referential.py`: checks references, validates linked IDs, blocks unsafe deletes, and cleans dependent data when required

## What this folder owns

- delete protection for referenced categories, symptoms, products, remedies, red flags, foods, and health issues
- payload validation for linked entities
- cleanup routines for references and link tables
- fallback category creation for recategorization flows

## How this folder works

1. Admin routes call validation helpers before writing or deleting.
2. The validator checks current IDs and link usage through the store.
3. It raises `400` for missing references or `409` for conflicts.
4. For selected cleanup paths, it rewrites dependent records to keep the dataset consistent.

This folder is the safety net that stops admin edits from leaving broken relationships behind.
