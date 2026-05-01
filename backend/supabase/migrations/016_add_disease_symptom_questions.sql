-- Add health-issue-context question sets to disease_symptoms links.
-- Questions are now modeled per (health_issue, symptom) relationship.

ALTER TABLE disease_symptoms
    ADD COLUMN IF NOT EXISTS questions JSONB DEFAULT '[]';

-- One-time bootstrap: copy existing symptom-level questions to each link
-- where link-level questions are still empty.
-- Guarded so migration still succeeds if symptoms.questions was already removed.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM information_schema.columns
        WHERE table_schema = 'public'
          AND table_name = 'symptoms'
          AND column_name = 'questions'
    ) THEN
        UPDATE disease_symptoms AS ds
        SET questions = COALESCE(sym.questions, '[]'::jsonb)
        FROM symptoms AS sym
        WHERE sym.id = ds.symptom_id
          AND COALESCE(ds.questions, '[]'::jsonb) = '[]'::jsonb
          AND COALESCE(sym.questions, '[]'::jsonb) <> '[]'::jsonb;
    END IF;
END;
$$;
