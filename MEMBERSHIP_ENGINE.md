# OPAI membership engine — additive rollout

Base: `OPAI-with-admin-console.zip`. Existing auth, RAG, academic, Resume Lab, project and Gmail services remain in place. No existing database tables are replaced. Changes are limited to new membership module, router registration, the existing AI/email/upload quota integration points, account export/deletion and membership/admin UI. Resume Lab source is unchanged.

## Enable safely
1. Backup Supabase; apply existing migrations 0001–0005 if not already applied, then `opai-backend/supabase/migrations/0006_memberships.sql`. Creates two server-only tables, with RLS enabled and no client privileges.
2. Deploy the updated Render backend with `MEMBERSHIP_ENABLED=false` (default). Existing legacy caps still apply. Preserve all actual credentials and `ADMIN_USER_IDS`.
3. Build frontend (`npm ci`, `npm run build`) and deploy Vercel. Check `/membership` and `/admin`.
4. Verify configured object storage capacity and AI provider budgets. Existing R2 adapter is unchanged: without credentials file uploads return 503, even if a plan has a nominal allowance. The new module does not connect Drive, Dropbox or Cloudinary or buy storage.
5. On a staging backend, set `MEMBERSHIP_ENABLED=true` after migration. Once enabled, plan file limits replace the existing global `STORAGE_QUOTA_MB` and `MAX_UPLOAD_MB` values; existing AI/Gmail safety caps remain. Enable production only after real-account isolation, upload and provider tests pass. Set false to revert to legacy limits without deleting data.
6. Visit `/admin`. Enter a verified account UUID with an existing OPAI profile, choose Pro or Pro+ and duration, then confirm. This is a complimentary manual test grant, never a paid order. Free revokes the grant; expiration also returns the account to Free. Existing files are not deleted on downgrade. New uploads are blocked if over quota.

## Limits
| Plan | List price / month | File quota | Per file | Email attempts / UTC month | Email attempts / UTC day | Shared AI requests / UTC day |
|---|---:|---:|---:|---:|---:|---:|
| Free | ₹0 | 100 MiB | 5 MiB | 10 | 5 | 30 |
| Pro | ₹29 | 1 GiB | 25 MiB | 50 | 10 | 80 |
| Pro+ | ₹99 | 5 GiB | 50 MiB | 500 | 30 | 180 |

UI uses familiar MB/GB labels; implementation uses binary units. AI allowance is shared across KARNA, Academics AI, Resume Lab AI, IIT Mail AI, Project AI, attendance timetable extraction and research review. GitHub metadata imports and local knowledge uploads have separate request limits. Valid AI requests reserve a credit. Handled validation and provider errors return the reservation, including explicit stream errors. In-flight requests may temporarily reduce the available balance. Email counters reserve before sending; provider failures/ambiguous responses consume credits. Usage starts when enforcement is enabled, not retroactively. UTC calendar buckets reset naturally, and removing chat/mail history does not reset counters. Existing rolling AI and Gmail safety limits can reduce effective capacity. No rollover. Concurrent counters use conditional SQL upserts; storage reservations use transaction locks. Pending uploads count against file quota and can be removed after the signed PUT URL expires. Object storage only: extracted text, embeddings and structured database data retain existing separate limits. Current RAG and Resume Lab import size limits are unchanged.

## New API routes
- GET `/membership/plans` public catalogue.
- GET `/membership/usage` authenticated owner-only counters.
- GET `/me/membership` existing response extended when enabled.
- GET `/admin/membership/overview` administrator-only aggregate plan and usage metrics.
- POST `/admin/membership/grant` administrator-only temporary access (`user_id`, `plan`, `days`), no payment processing.
- GET `/storage/pending` authenticated owner-only pending uploads.

## Roadmap, not implemented by this upgrade
No paid checkout, webhooks, invoices, auto-renewal or billing ledger. No new implementation of Second Brain, proactive briefings, Opportunity Radar, Autopilot, Knowledge Graph, interviews, scheduled mail or advanced feature-level gates. Existing implementations retain their functionality. Pricing comparison is a roadmap; do not advertise all listed features as live. Confirm AI unit economics and actual storage capacity before selling. This is a subscription entitlement foundation, not a production billing system.

## Validation
Run `pytest -q` in backend and `node --test tests/*.test.mjs` plus `npm run build` in frontend. SQLite and mocked provider tests do not establish Postgres RLS, real Gmail, Groq, R2 or Vercel behavior. The new Postgres SQL must be tested in staging before production.
