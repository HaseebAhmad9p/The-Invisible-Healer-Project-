ALTER TABLE chat_sessions
  ADD COLUMN IF NOT EXISTS health_issue_copy_from_symptom boolean DEFAULT false,
  ADD COLUMN IF NOT EXISTS health_issue_is_derived_from_symptom boolean DEFAULT false,
  ADD COLUMN IF NOT EXISTS derived_from_symptom_id text;