# Resume Lab backend — deployment and API

The existing `/resume` page keeps its Models, Build, Analyse, Improve and Personalize tabs. A private authenticated workspace now replaces browser-only persistence. No new paid storage service or R2 configuration is needed for this module: Supabase Postgres stores structured drafts, extracted text, target settings, and up to 10 named snapshots. Original import files are not retained. Other OPAI modules may still need R2.

## Deploy in this order

1. Back up the database. In the Supabase SQL Editor, run `supabase/migrations/0005_resume_workspaces.sql` (safe to rerun on the same schema). This assumes the preceding migrations have already been applied. The SQL creates an owner-only table and row-level security policy. For fresh installations, apply 0001 through 0005 in order.
2. Preserve your actual `.env`, Git repository and Render/Vercel environment settings. Copy the updated source over the previous repo. No secrets or test databases are included.
3. Deploy the backend on Render (existing root `opai-backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`). `python-docx` is now a production dependency. Existing `DATABASE_URL`, `SUPABASE_URL` and JWT verification configuration remain necessary. `GROQ_API_KEY` is required only for AI actions. No additional key is required for the rules-based checker or export.
4. Deploy the frontend after the backend is healthy. Ensure its existing `VITE_API_URL` points at the backend. Run `npm ci` and `npm run build` locally first.
5. Test with two separate Supabase accounts in a staging environment. Verify that the saved resume, versions and imported text never appear in the other account. Test live Groq with non-sensitive sample content.

## API contract

All routes require a verified Supabase bearer token. The server derives the owner from the token, never from user-supplied IDs.

| Method and path | Purpose |
|---|---|
| GET `/resume/workspace` | Load current draft, revision, snapshot metadata, or old saved resume |
| PUT `/resume/workspace` | Validate and save draft using `{revision,data,checkpoint}`; optional named checkpoint |
| POST `/resume/workspace/versions/{id}/restore` | Restore a named checkpoint with `{revision}` |
| POST `/resume/workspace/versions/{id}/delete` | Delete checkpoint with `{revision}` |
| DELETE `/resume/workspace` | Delete the workspace, versions and legacy saved page |
| POST `/resume/analyse` | Deterministic checklist from `{text,keywords}` |
| POST `/resume/extract` | Extract PDF/DOCX/TXT/MD text from `{filename,content}` (base64) |
| POST `/resume/export` | Generate DOCX or TXT from `{resume,format,tpl?}` (`tpl` = `{layout,font,accent}`, optional); returns base64 bytes and MIME type |
| POST `/resume/ai` | KARNA review, one-bullet rewrite or tailored summary/cover letter; `{task,text,job,role,company}` |

Existing `/me/export` includes the workspace and full snapshot data. Existing `/me` deletion removes Resume Lab's rows. Autosave is debounced, with a visible save status, manual retry, and a warning on leaving an unsaved page. An outdated revision receives HTTP 409 rather than overwriting a newer draft. Copy unsaved work before reloading after a conflict. Older generic saved data under `opai-resume-v1` is read and migrated on the first successful typed save; browser-only legacy data is recovered only when the authenticated workspace is absent. Review recovered data before relying on it.

## Layouts

`tpl.layout` is one of `classic` (the original look), `modern`, `minimal`, `elegant` or `compact`. All are single-column. `compact` uses smaller type and tighter spacing for a resume that would otherwise spill past one page. The layout is stored in the workspace with the font and accent; drafts saved before layouts existed load as `classic`. The on-screen paper and print are CSS (`src/resume/resume.css`, `.lay-*`); the Word file is built by `app/modules/resume/docx_export.py`. Deploy the backend before the frontend: the new frontend sends `layout` and `tpl`, which an older backend rejects with 422.

## Limits and scope

- Current workspace JSON: 256 KiB; 10 named snapshots, with per-field limits. These database limits are independent of advertised subscription storage allowances.
- Imported files: 2 MiB; PDF: up to 25 pages, unlocked and text-readable; DOCX expansion: 12 MiB, up to 300 ZIP entries. Extraction returns up to 40,000 characters. Scanned PDFs require OCR outside this module. Original bytes are not retained. PDF parsing is in-process; use isolated workers and resource limits for hostile public uploads at scale.
- AI requests use the existing process-local `ai_guard` and server Groq configuration. AI results are suggestions, not verified factual claims. Users approve rewrites and summaries before applying. Do not send sensitive data unnecessarily. For production across multiple workers, implement centralized rate limiting and actual plan entitlements.
- The server checker is a transparent heuristic, not a certified employer ATS or hiring probability. The existing Score, What to do and Keywords cards automatically use the server results after a short debounce. The original local checklist is explicitly labelled as a preview while waiting or if the backend is unavailable; scores may differ because the rubrics differ.
- DOCX/TXT export is generated by the backend; PDF export remains the browser print-to-PDF layout. DOCX follows the chosen design: the same layout, font (Arial or Georgia) and accent colour as the on-screen paper, on A4. It is built only from ordinary paragraphs (no tables, text boxes or images) so ATS parsers and the Resume Lab importer read it in natural order. Original imported documents and generated AI responses are not automatically archived; accepted content is saved in the workspace. No new external integrations, OCR, payment processing or premium entitlement enforcement are included.

## Verification performed

- `pytest -q`: 68 passed, 1 skipped (SQLite test environment, including Resume Lab, verified authentication, isolation and version-limit regression tests). Live Supabase/RLS, real Groq responses, production frontend and browser end-to-end testing were not performed here.
- All 68 frontend JS/JSX source files parsed; 158 relative imports resolved with exact filename case. Two Node auth route tests passed. All six resume templates plus the empty default validated against the backend schema.
- Full Vite build blocked by missing npm package cache (`yallist`); run locally or on CI with registry access.
