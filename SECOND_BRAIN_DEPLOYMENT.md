# KARNA Second Brain — Phase 1

This upgrade adds a private, opt-in workspace context panel in the existing KARNA chat. It does not replace the existing chat, RAG, payment, membership, Resume Lab, authentication or storage engines.

## Deploy
1. Preserve existing `.env` files and `.git`; copy the updated source files into your existing repository.
2. Existing database migrations must already be applied, including 0005 (Resume Lab), 0006 (memberships) and 0007 (manual payments) if those modules are used. No new migration is required for Second Brain; personal notes use `user_data` with existing RLS and ownership checks.
3. Leave your existing Render environment variables unchanged. `SECOND_BRAIN_ENABLED=true` is the default; set `false` to disable new workspace context retrieval. Personal notes remain readable, editable and deletable. With `MEMBERSHIP_ENABLED=true`, context access is server-gated to active Pro or Pro+; with membership enforcement off, it is available for beta testing.
4. Deploy the backend first. In `opai-react`, run `npm ci` and `npm run build`; then deploy the frontend.
5. Sign in to KARNA, open Second Brain, save a short memory note, select categories and preview context. Use selected context and ask a question. Verify source labels on the response, then turn off context and use a new conversation to test without context. Test with another account and with Free and Pro membership.

## Context
- Personal notes (first 1,000 characters), upcoming exams/events, study records, project progress, resume skills/target, and counts of tracked programs and saved hackathons.
- Uses saved server data only. Preview is a point-in-time snapshot. No email contents, tokens, raw document bodies or dedicated resume contact fields are retrieved; free-text fields may contain personal information entered by the user.
- No automatic knowledge extraction, actual application-status tracking, background briefing, agent actions, or knowledge graph in this phase.
- Selected categories apply until turned off or page reload. Each request independently sends the selection. Existing Documents and Past chats controls are unchanged.
- Context can be sent to the existing Groq model and saved in chat sources. Turning off retrieval or deleting notes does not erase earlier chat messages; delete those chats if needed.
- Notes are included in existing account export and account deletion. Notes are bounded and subject to the existing user-data storage quota.

## API
- GET `/karna/second-brain` — availability and current user notes
- PUT `/karna/second-brain/notes` — save explicit memory notes (max 4,000 characters)
- DELETE `/karna/second-brain/notes` — clear notes
- POST `/karna/second-brain/preview` — preview selected saved categories (no LLM call)
- Existing KARNA message and stream endpoints accept optional `workspace_context` and `local_date`; older clients remain compatible.

## Verification
85 backend tests passed, one skipped, using local SQLite and mocked external services. Live Supabase, model integration and frontend production build must be verified after deployment.
