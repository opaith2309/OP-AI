# OPAI Daily Intelligence Briefing

## What changed

The existing `/today` page has a new responsive KARNA briefing card. Click **Generate briefing** to retrieve a private, read-only snapshot of saved exams, calendar events, academic focus, project steps, resume skills and tracked opportunity bookmark counts. **Refresh briefing** reads the latest synced records. The original planner, calendar, reminders and all previous features are preserved.

The recommendation engine is deterministic. It suggests study and project blocks and ranks current exams/events ahead of future exams and general work. Suggested durations are not commitments or deadlines. Project completion represents checked, enabled Project Studio steps, not independently verified development progress. Only a bounded number of records are shown. The briefing does not discover live opportunities or infer application status. It does not automatically write tasks, call Groq, send email or run background jobs. No extra external service or migration is needed.

## Deploy

1. Preserve `.git` and private `.env` files when copying this release into your existing repository. Keep all current Render and Vercel variables.
2. No new SQL migration; retain previously applied migrations (including membership and manual payments).
3. Optional Render setting: `DAILY_BRIEFING_ENABLED=true` (default true). Set false to pause only the new briefing. It also respects `SECOND_BRAIN_ENABLED` and the existing paid access gate: Pro/Pro+ when membership enforcement is on, all authenticated users when in beta mode (membership enforcement off).
4. In `opai-react`, run `npm ci` and `npm run build`. Commit and push only after a successful build. Deploy updated Render backend before Vercel frontend.
5. Log in and open `/today`. Add a saved exam, wait for the existing cloud sync to complete, then generate or refresh the briefing. Test with a second account to confirm isolation. Test a Free account with membership enforcement enabled to verify denial.

## API

- `GET /briefing/status` — authenticated availability flag.
- `GET /briefing/today?local_date=YYYY-MM-DD` — authenticated private snapshot. Browser sends its local date; absent date defaults to UTC. No client-provided owner IDs. Explicit user-id filters and existing RLS session apply. Both responses are private/no-store. No database writes.

The UI only loads the private briefing after the user requests it. This uses the latest server-saved data, not unsynced local edits. There is no scheduled delivery; automatic daily notifications would require a separate scheduler and consent.

## Verification

- 88 backend tests passed, one skipped, including three new briefing tests (SQLite, mocked external integrations).
- Two existing frontend authentication tests passed.
- 74 JS/JSX files parsed and 178 relative import paths verified.
- Full Vite build not run: offline npm install failed because yallist was not cached. Live deployment, browser rendering, real Supabase/RLS and provider testing remain pending.
