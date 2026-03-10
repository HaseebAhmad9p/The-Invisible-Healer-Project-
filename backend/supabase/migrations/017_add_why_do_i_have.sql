-- Add "Why do I have [Health Issue]" fields to health_issues
ALTER TABLE health_issues
    ADD COLUMN IF NOT EXISTS why_do_i_have_html TEXT,
    ADD COLUMN IF NOT EXISTS why_do_i_have_text TEXT;
