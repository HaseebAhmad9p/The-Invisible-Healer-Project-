-- Add remedy continuation docs to disease_symptoms links.
-- This stores HI -> Symptom <-> Remedy chunks similar to product chunks.

ALTER TABLE disease_symptoms
    ADD COLUMN IF NOT EXISTS doc_remedy_chunks JSONB DEFAULT '[]';
