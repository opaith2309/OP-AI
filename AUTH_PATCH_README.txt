OPAI — Authentication and CORS patch

Copy these files into your existing repository at the same paths. This is a targeted patch, not a full repository. No secrets or .git directory included.

Render (existing op-ai-krh0 service): Environment:
  FRONTEND_URL=https://opai.live
  CORS_ORIGINS=https://opai.live,https://www.opai.live,https://opai-final.vercel.app
  SUPABASE_URL=https://YOUR-PROJECT.supabase.co (match Vercel)
Save and redeploy. Existing manually configured services will not necessarily inherit render.yaml. Keep your existing private environment variables; never replace them with .env.example.

Vercel: VITE_API_URL=https://op-ai-krh0.onrender.com; VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY from the same Supabase project. Check public/config.js has no stale override. Redeploy.
Supabase Auth URL Configuration: Site URL=https://opai.live; allow exact /login callback on each host used (https://opai.live/login, https://www.opai.live/login, https://opai-final.vercel.app/login). Use a single canonical production host; redirect aliases before initiating OAuth. Do not redirect the Supabase OAuth callback to a different origin mid-flow. Confirm email should be on.

Local tests: backend pytest 62 passed / 1 skipped. Explicit CORS preflight: all three OPAI origins 200; untrusted origin 400; unauthenticated GET /data 401 with CORS headers. Changed JS files passed node --check; 2 destination tests passed. Full Vite build unavailable because npm dependencies were not cached. Live Google OAuth, email login and deployment were not tested. Cloud sync still falls back to local data if backend is unavailable at boot; reload after service recovery. No change to backend JWT checks or DB isolation.

Run locally: cd opai-react; npm ci; npm run build; node --test tests/auth-params.test.mjs. Test Google sign-in, email login, refresh, navigation to KARNA/Academics, logout, account switch, and /data in Network tab before launch.
