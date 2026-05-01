-- Force Supabase PostgREST to refresh newly added columns/functions.
NOTIFY pgrst, 'reload schema';
