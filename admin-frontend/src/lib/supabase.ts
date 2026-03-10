import { createClient } from "@supabase/supabase-js";

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL;
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY;
const anonKeyPlaceholder = "REPLACE_WITH_SUPABASE_ANON_KEY";

const isValidSupabaseUrl = (value: string | undefined): value is string => {
  if (!value) return false;
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
};

if (!isValidSupabaseUrl(supabaseUrl) || !supabaseAnonKey || supabaseAnonKey === anonKeyPlaceholder) {
  throw new Error(
    "Invalid Supabase frontend config. Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in admin-frontend/.env.local (use anon key, not service role)."
  );
}

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    autoRefreshToken: true,
    persistSession: true,

    // ✅ IMPORTANT: session ends when browser is closed
    storage: window.sessionStorage,

    detectSessionInUrl: true,
  },
});
