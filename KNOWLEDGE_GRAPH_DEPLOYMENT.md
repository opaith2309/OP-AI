# KARNA Personal Knowledge Graph

## Deploy
- No new SQL migration or provider account. Retain existing migrations (including memberships) and environment variables.
- Optional Render flag: `KNOWLEDGE_GRAPH_ENABLED=true` (default). Set false to disable graph generation and future graph context retrieval.
- Available to Pro+ when membership enforcement is enabled; beta access when enforcement is off. Chat context additionally requires Second Brain enabled.
- Deploy backend before frontend. Run `npm ci` and `npm run build` in `opai-react` before pushing. Keep existing .git and private .env files.
- Visit `/knowledge-graph` or Menu → Knowledge Graph. In KARNA, open Second Brain, select Personal Knowledge Graph, preview and apply. Send a message. Turn context off when not needed.

## Implementation
- GET /knowledge-graph/status and GET /knowledge-graph require authentication. Server derives owner from the verified token. The graph is read-only, generated from saved workspace metadata. No persisted graph database or external AI calls for the explorer.
- Nodes: listed skills, career target, subjects, study units, exams, project names, paper titles, research topic, ready file names, KARNA library titles, selected professor names and catalog areas, saved opportunity names.
- Edges: exact normalized stack/skill matches, exact unambiguous subject/exam matches, saved subject/unit relationships, papers grouped in the same research workspace, listed skills alongside target, directory area classification. They are not verified qualifications, eligibility, relevance or causation. Isolated records remain visible.
- Catalog snapshot for selected professors derives from existing frontend directory, with only id, name, institute and area; it is not independently verified. Regenerate if the source catalog changes.
- Private browser graph export is JSON, not a public portfolio. Original content, document bytes, email templates, credentials, grades and contact fields are not collected. User-written titles may themselves contain sensitive information; review before sharing or using AI. Graph returns bounded lists and saved records only; unsynced edits may be missing.
- KARNA optional graph context uses a bounded 4,500-character JSON excerpt, with at most 12 recorded relationships and 30 record labels. Selected context may be sent to the existing AI provider and saved alongside a response. It consumes the usual shared AI request allowance; earlier messages remain after disabling graph context. No automatic background extraction, semantic relationship inference, or graph editing.
- Validate account isolation with two accounts and check Pro+ restrictions before production use.

## Checks
- SQLite/mocked-provider backend tests: 100 passed, 1 skipped.
- 80 frontend JS/JSX files and 209 relative imports statically checked; 2 frontend authentication tests passed. Production build and live Supabase/provider tests still required.
