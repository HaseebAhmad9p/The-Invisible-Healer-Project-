BEGIN;

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE OR REPLACE FUNCTION public.set_row_updated_at()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION public.generate_public_request_id()
RETURNS text
LANGUAGE plpgsql
AS $$
DECLARE
    chars text := 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    result text := 'CONS-';
    i integer;
BEGIN
    FOR i IN 1..6 LOOP
        result := result || substr(chars, floor(random() * length(chars) + 1)::integer, 1);
    END LOOP;
    RETURN result;
END;
$$;

CREATE OR REPLACE FUNCTION public.assign_public_request_id()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.public_request_id IS NULL OR btrim(NEW.public_request_id) = '' THEN
        LOOP
            NEW.public_request_id := public.generate_public_request_id();
            EXIT WHEN NOT EXISTS (
                SELECT 1
                FROM public.consultation_requests
                WHERE public_request_id = NEW.public_request_id
            );
        END LOOP;
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION public.touch_chat_session_from_message()
RETURNS trigger
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE public.chat_sessions
    SET updated_at = NOW()
    WHERE session_id = NEW.session_id;
    RETURN NEW;
END;
$$;

COMMIT;
