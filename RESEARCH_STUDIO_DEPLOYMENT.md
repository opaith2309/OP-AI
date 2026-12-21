# Research Studio — additive update

Source: OPAI Opportunity Radar edition. No existing feature or migration removed. The research router and page are new. Existing integration files changed only for configuration, routes, menu/login navigation and exclusion from generic browser cloud mirroring.

## Deployment
- Existing Supabase migrations through 0007 remain required for the previous modules. No new SQL migration for Research Studio: validated state is saved under `opai-research-v1` in the existing RLS-protected `user_data` table. Existing account export/delete includes the key. No new credentials or storage provider required.
- Optional Render setting `RESEARCH_STUDIO_ENABLED=true` (default). Set false to pause edits, extraction and AI, while retaining read/export/delete.
- Deploy backend, then run `npm ci` and `npm run build` in opai-react, then deploy frontend. Open `/research` through menu. Keep existing .env and git history locally.

## Features and limits
- Up to 20 paper records per account. User-entered title, authors, year, venue, DOI/source identifier, reading status, notes and excerpts. Max 12,000 characters per stored excerpt. Existing user_data shared 10 MiB aggregate and 2 MiB per-key limits apply. Saves are explicit, last-write-wins across devices. No full file storage; only extracted text. Import reuses the existing resume document extraction helper (2 MiB maximum, PDF up to 25 pages, no OCR; DOCX/TXT/Markdown accepted). Truncated imports are labeled.
- Literature matrix and reference text export use user-entered metadata, not verified citation formatting. JSON export of workspace and analysis; user can delete workspace. No external metadata resolution.
- Publication checklist and manual research plan. No automated submission or guarantee of publication.
- Professor discovery uses the existing IIT directory snapshot, filter by area and name/institute, first 30 matches. No live validation of positions or faculty research areas.
- Research library/planning available to all signed-in users. AI review, compare and proposal outline require Pro+ when membership enforcement is enabled; beta access otherwise. AI uses existing Groq adapter and ai_guard (one shared request credit, provider rate limit, failed requests may consume credit). Explicit consent per request. Only saved topic/question, selected paper titles/IDs and first 6,000 characters per excerpt are sent, max 3 papers. Save changes before requesting review. Model output evidence IDs and exact quotes are validated, but interpretations and other generated text are not independently verified. AI result stays in browser memory until exported. No web search, autonomous outreach, DOI verification or full systematic review.

## Checks
- Backend: 94 passed, 1 skipped (SQLite, mocked external AI). Frontend static checks: 76 JS/JSX files, 191 relative imports. Test live Supabase, Groq and browser flows before release. Full Vite build not verified if dependencies unavailable.
- Test two accounts, plan access, import, library persistence, exports, deletion, and verify the selected excerpts before consenting to AI. Never upload sensitive or unpublished research without authorization.
