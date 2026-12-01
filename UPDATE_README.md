# OPAI — consolidated frontend and backend refinement

Base: the latest user-provided `opai(3).zip`. This revision retains the newer Hackathons layout and Projects import fix, restores the prior pricing and KARNA brand updates, and connects the original Resume Lab UI to a dedicated authenticated backend. No redesign of the existing five Resume Lab tabs, model templates, hero, or print layout. Save/version controls are collapsible; optional AI actions use the existing card styling. Server analysis now appears directly in the existing score and keyword cards, with a labelled local preview if unavailable.

## Deploy in order
1. Back up the database, then run `opai-backend/supabase/migrations/0005_resume_workspaces.sql` in Supabase SQL Editor after migrations 0001–0004. The migration is safe to rerun on the same schema.
2. Keep your existing `.git` directory and actual `.env` files. Copy the contents of this archive's `opai` directory over your checkout, review Git changes, and test locally. Actual private credentials, Git history, caches and test databases are excluded.
3. On the backend, install `requirements.txt`; deploy as a Render Web Service using `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Preserve your Supabase and Groq settings. Resume Lab needs no extra object storage subscription; other existing file modules still use R2 when configured.
4. In `opai-react`, run `npm ci`, `node --test tests/*.test.mjs` and `npm run build`. Verify Vercel root `opai-react`, output `dist`, and existing environment variables. Deploy backend before frontend.
5. Test with two separate real accounts: save and reload a resume, restore a version, import a PDF/DOCX, run server analysis, and check account deletion/export and AI review. See `opai-backend/docs/RESUME_LAB.md`.

## Verified here
- 68 backend tests passed, 1 skipped (SQLite and mocked external services).
- 68 JS/JSX source files parsed, 158 case-sensitive relative imports resolved; 2 Node auth route tests passed.
- 52 Python files parsed; 7 resume schema compatibility checks passed.
- Full Vite build could not be run because offline npm installation lacks the cached `yallist` dependency. Live Supabase, Groq, Gmail, object storage, browser and deployment smoke tests are pending.

## Scope and limits
- Free / Pro ₹29 / Pro+ ₹99 pricing and recorded usage UI are present. Payments, paid activation, subscription quota enforcement and planned premium features are not implemented; paid checkout remains disabled.
- Resume Lab stores private structured drafts, imported text and up to 10 named snapshots in existing Supabase Postgres. Import is capped at 2 MiB; original bytes are not retained. PDF print uses the existing frontend; DOCX/TXT use the backend. Scanned PDFs require OCR outside this module. Resume analysis is a heuristic, not a certified employer ATS score.
- AI calls depend on a configured provider, and production costs/quotas must be verified before selling subscriptions.

## Newer membership upgrade
See `MEMBERSHIP_ENGINE.md` for the additive quota engine, activation flag, migration 0006 and updated limitations. Prior verification above describes the previous revision.
