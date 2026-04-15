BEGIN;

ALTER TABLE IF EXISTS public.disease_symptoms
    DROP COLUMN IF EXISTS questions;

COMMIT;
