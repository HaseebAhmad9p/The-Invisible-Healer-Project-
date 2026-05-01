-- 019_update_consultation_status_workflow.sql
-- Align consultation lifecycle statuses with operations workflow.

BEGIN;

-- Normalize legacy statuses to the new workflow states.
UPDATE consultation_requests SET status = 'created' WHERE status = 'new';
UPDATE consultation_requests SET status = 'scheduled' WHERE status = 'triaged';
UPDATE consultation_requests SET status = 'completed' WHERE status = 'closed';
UPDATE consultation_requests SET status = 'cancelled' WHERE status = 'spam';

-- Replace old status constraint with the new lifecycle states.
ALTER TABLE consultation_requests
  DROP CONSTRAINT IF EXISTS consultation_requests_status_check;

ALTER TABLE consultation_requests
  ADD CONSTRAINT consultation_requests_status_check
  CHECK (status IN ('created', 'scheduled', 'cancelled', 'appeared', 'completed'));

ALTER TABLE consultation_requests
  ALTER COLUMN status SET DEFAULT 'created';

COMMIT;
