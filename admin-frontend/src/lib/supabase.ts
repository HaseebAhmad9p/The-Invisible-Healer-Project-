import { createClient } from "@supabase/supabase-js";

const env = import.meta.env as Record<string, string | boolean | undefined>;
const supabaseUrl =
  (typeof env.NEXT_PUBLIC_SUPABASE_URL === "string" && env.NEXT_PUBLIC_SUPABASE_URL) ||
  (typeof env.VITE_SUPABASE_URL === "string" && env.VITE_SUPABASE_URL);
const supabasePublishableKey =
  (typeof env.NEXT_PUBLIC_SUPABASE_ANON_KEY === "string" && env.NEXT_PUBLIC_SUPABASE_ANON_KEY) ||
  (typeof env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_DEFAULT_KEY === "string" &&
    env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_DEFAULT_KEY) ||
  (typeof env.VITE_SUPABASE_ANON_KEY === "string" && env.VITE_SUPABASE_ANON_KEY);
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

if (!isValidSupabaseUrl(supabaseUrl) || !supabasePublishableKey || supabasePublishableKey === anonKeyPlaceholder) {
  throw new Error(
    "Invalid Supabase frontend config. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY in admin-frontend/.env.local (or use NEXT_PUBLIC_SUPABASE_PUBLISHABLE_DEFAULT_KEY / the legacy VITE_SUPABASE_* names). Use a public key, not the service role key."
  );
}

export const supabase = createClient(supabaseUrl, supabasePublishableKey, {
  auth: {
    autoRefreshToken: true,
    persistSession: true,

    // ✅ IMPORTANT: session ends when browser is closed
    storage: window.sessionStorage,

    detectSessionInUrl: true,
  },
});
