-- ============================================
-- Migration 023: Auth action tokens
-- Email verification + password reset one-time tokens
-- ============================================

CREATE TABLE IF NOT EXISTS public.auth_action_tokens (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES public.app_users(id) ON DELETE CASCADE,
    action TEXT NOT NULL CHECK (action IN ('email_verify', 'password_reset')),
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_auth_action_tokens_user_action
    ON public.auth_action_tokens(user_id, action, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_auth_action_tokens_expires_at
    ON public.auth_action_tokens(expires_at);

ALTER TABLE public.auth_action_tokens ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "service_role_all_auth_action_tokens" ON public.auth_action_tokens;
CREATE POLICY "service_role_all_auth_action_tokens"
    ON public.auth_action_tokens FOR ALL
    USING (auth.role() = 'service_role');

GRANT ALL ON public.auth_action_tokens TO service_role;
