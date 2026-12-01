# OPAI Opportunity Radar

Additive feature based on the Daily Intelligence repository. Existing modules and SQL migrations remain unchanged. The new `/radar` page is linked in the workspace menu and allowed by the protected login redirect. It uses authenticated `/radar/status` and `POST /radar/search` requests. The private shortlist is written through the existing `/data/opai-radar-saved-v1` endpoint; last successful save wins across devices. Existing program/hackathon bookmarks are read but never overwritten. The new key is excluded from browser cloud-sync mirroring because it is saved directly to the server.

## Deployment

1. Preserve your `.git` and private `.env` files when copying this source into your existing repository.
2. No new SQL migration or API key is necessary. Optional Render setting: `OPPORTUNITY_RADAR_ENABLED=true` (default true). Set false to disable Radar requests independently of existing services.
3. In `opai-react`, run `npm ci` and `npm run build`. Push to your repository only after success. Deploy Render backend first, then Vercel frontend.
4. Sign in at `/radar`. Test browsing, category filtering, past dates, shortlist persistence, and the opt-in resume context as two different users. With memberships enabled, Free accounts can browse and use manual interest keywords; only Pro/Pro+ can use private resume-based ranking. With enforcement off, resume-based ranking is open for beta testing.

## Catalog maintenance and limitations

The checked-in snapshot is generated from `src/programs/data.js` and `src/hackathons/data.js` (44 entries in this release). To regenerate it after editing those source files, run `node opai-react/scripts/export-radar.mjs` from the repository root. Commit the resulting `opai-backend/app/modules/radar/catalog.json` along with the source changes and redeploy the backend. Review the snapshot label when updating its sources. No live crawler, verification, automated applications, scholarship feed or new job listings are included. Research outreach links to the existing IIT Mail directory rather than claiming confirmed research vacancies. Source links may be generic listing pages. All dates are catalog-only or estimates, compared to the current IST calendar day; exact hours and extensions are not tracked. Past listed deadlines are hidden by default except when saved-only mode is requested. Keyword overlap ranks rather than excludes entries and does not verify eligibility. No external LLM call is made and no resume contact details are included in the matching response.

## Verification

Backend suite: 91 passed, 1 skipped, using SQLite and mocked providers. Live Supabase and browser production checks remain necessary. Concurrent edits to the same shortlist use the existing last-write-wins data endpoint.
