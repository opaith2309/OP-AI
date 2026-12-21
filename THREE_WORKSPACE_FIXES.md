# OPAI — Knowledge Graph, Research Studio, Opportunity Radar repair

Source: user's `opai (2)(1).zip`. Other backend modules and migrations are retained as uploaded. The uploaded version did not include the previous Autopilot module; this repair does not merge older repositories.

## Fixed
- Knowledge Graph was registered as a route, but its menu ID was absent from the menu navigation allowlist. It now opens normally. Its API status distinguishes disabled vs Pro+ entitlement, and displays successful private workspace retrieval.
- Research and Radar accessed `membership_grants` using the per-user database session. Migration 0006 revokes authenticated-role access to this table. Both now read membership only through a short-lived server session, using the authenticated user's ID. Private workspace reads/writes continue through scoped sessions. No RLS changes required.
- Research has a backend professor discovery endpoint, status endpoint, retry control, and explicit AI-configuration state; existing save/import/review functionality remains. The directory is a catalog, not a live-verified feed. Research workspace saves remain last-write-wins across devices.
- Radar has an authenticated `/radar/shortlist` PUT endpoint; it validates catalog IDs and serializes dedicated shortlist writes. Old clients writing through the generic data route are not covered by this serialization. Catalog ranking, dates and resume-based matching retained.
- The three pages use the existing authenticated API client with a longer timeout for cold starts. No simulated results. All green readiness ticks removed from the main menu; space reclaimed for labels.

## Deployment
No new migration needed. Apply missing existing migrations only, in numerical order. These features require existing `user_data`, `resume_workspaces`, `membership_grants` (when membership is enabled), `subjects`, `projects`, `documents`, and `karna_knowledge` tables. Keep existing database and security policies intact. Use the database owner/server connection for Render DATABASE_URL, not an anon/authenticated client credential. Never publish the password. For Research AI, GROQ_API_KEY and GROQ_MODEL must be valid. Keep existing Render settings and set the following feature flags if desired:

```
KNOWLEDGE_GRAPH_ENABLED=true
RESEARCH_STUDIO_ENABLED=true
OPPORTUNITY_RADAR_ENABLED=true
```

These default to true. Keep membership enforcement unchanged. Knowledge Graph and Research AI require Pro+ when memberships are enabled; Radar browsing, shortlist and Research library work on Free; resume personalization requires Pro or Pro+.

Use Vercel `VITE_API_URL` for the HTTPS Render service URL. Build `npm ci && npm run build` in `opai-react`, then push to GitHub and deploy Render before Vercel. Retain private `.env` and `.git` locally; they're intentionally excluded from this package. Verify `/ready` on Render. On OPAI, test each module using a normal account and a Pro+ test grant. Verify a saved Radar item and research paper appear in Knowledge Graph after refresh. A blank graph with no saved records is expected. Check Render logs for API errors and request IDs; do not disable RLS to bypass permissions.

## Testing
Three independent full rounds using fresh SQLite databases: 105 passed, 1 skipped each. Seven Node tests and static syntax/import checks passed per round (85 JS/JSX files, 221 imports). Five new backend regression tests include signed test JWTs, simulated restricted membership role, simultaneous shortlist mutations, private research import/review, graph integration, and CORS/no-cache. Actual Postgres RLS, live Groq, production Render/Supabase and full Vite build are not verified here; npm installation could not complete in this environment. AI responses in tests are mocked. No live user data touched.
