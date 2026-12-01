# OPAI — Resume Lab backend update

This repository builds on the previous OPAI full repository (membership plans and KARNA logo changes retained). Read `opai-backend/docs/RESUME_LAB.md` for setup, API endpoints, safety limits and testing details.

## Required first step
Run `opai-backend/supabase/migrations/0005_resume_workspaces.sql` once in your Supabase SQL Editor, after earlier migrations. Then deploy the backend followed by the frontend. Preserve your existing private environment configuration and Git history.

Backend checks: 66 tests passed, 1 skipped. Frontend syntax and relative imports checked. Full npm/Vite build is not verified. AI tests used a mocked provider, not live Groq. Do not advertise paid feature enforcement until the subscription backend is complete.
