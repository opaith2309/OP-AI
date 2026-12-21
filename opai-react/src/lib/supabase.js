import { createClient } from '@supabase/supabase-js';

/* Public values (safe in client code). Set them in .env (see .env.example) and in Vercel > Settings > Environment Variables.
   NEVER put the service-role key or the database password in the frontend. */
const RT = (typeof window !== 'undefined' && window.OPAI_CONFIG) || {};
const url = RT.supabaseUrl || import.meta.env.VITE_SUPABASE_URL;
const key = RT.supabaseKey || import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;

// Capture callback metadata before supabase-js initializes and cleans the URL.
export const authCallback = (() => {
  const query = new URLSearchParams(window.location.search);
  const hash = new URLSearchParams(window.location.hash.slice(1));
  return {
    recovery: hash.get('type') === 'recovery' || query.get('type') === 'recovery',
    error: query.get('error_description') || hash.get('error_description') || '',
  };
})();

/* `supabase` is null if the env vars are missing; the UI says so instead of crashing. */
export const supabase = url && key
  ? createClient(url, key, { auth: { persistSession: true, autoRefreshToken: true, detectSessionInUrl: true } })
  : null;
