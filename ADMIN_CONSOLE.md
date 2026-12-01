# OPAI Admin Console (read-only)

This is an additive update to OPAI-final-refined-repository. Existing user routes, data models, migrations, KARNA, Resume Lab, storage and payment behavior are unchanged. The only existing backend code changes are the new configuration setting and router registration. No new database migration is required for this update; the previous migrations through 0005 must already be applied.

## Enable founder access

1. Sign in to your normal OPAI founder account. In Supabase Dashboard > Authentication > Users, find that account and copy its UUID (not the email address or a JWT).
2. In Render's backend service environment, add `ADMIN_USER_IDS=<your UUID>`. Multiple trusted administrators can be listed with commas. Leave blank to deny all users. A malformed list denies everyone. Do not put the setting in Vercel, public config, or frontend code.
3. Deploy the backend and then the frontend. Visit `/admin` on the OPAI domain and sign in if prompted. Try with a separate ordinary account: it must receive 403, whereas a request without a valid session must receive 401.
4. To revoke administrative access, remove the UUID from the setting and redeploy/restart the backend.

The admin route uses the existing verified Supabase JWT dependency and a server-side UUID allowlist. The server database connection must be able to read aggregate counts across existing tables. It intentionally does not set a user RLS context for this read-only endpoint. Verify live PostgreSQL behavior with your deployment; the automated tests here use SQLite. Do not expose a privileged database credential to the browser. Access to aggregate metrics is logged by UUID. No user records, contents or credentials are returned.

## Metrics and limits

`GET /admin/overview` returns current aggregate counts: app profiles (not all auth registrations), new profiles during the current UTC day plus six previous days, confirmed upload metadata bytes and file counts, pending uploads, retained conversations, saved KARNA user messages today, retained sent-mail logs today and this month, Gmail connections, saved resume workspaces, projects and knowledge sources. Deleted data can lower counts. Storage counts exclude other providers, database bytes and orphaned objects. No actual API usage/billing or error logs are collected. Billing, paid subscription counts, revenue, feedback and error aggregates remain explicitly unavailable. No write operations, plan changes, or user impersonation are offered.

## Verification

Backend pytest: 71 passed, 1 skipped (SQLite, mock integrations). Frontend auth redirect tests and static syntax/import checks run separately. npm dependencies were not fully cached; full production build must run locally (`npm ci && npm run build` in opai-react). No live services were changed or tested. Preserve your existing `.env` and `.git` when merging the archive; neither is included.
