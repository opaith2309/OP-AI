OPAI ACCOUNT + PROFILE PATCH

Based on the previously uploaded opai(2).zip and the earlier OPAI-login-cors-patch.zip. This combined patch includes the earlier auth changes so the new protected routes do not revert those fixes. If you have since edited any listed files, merge their changes rather than replacing blindly. No hackathons, loader, logo, or other page files are included.

Apply at the repository root. Preserve all real .env files and dashboard secrets. Existing backend /me, /me/export, /gmail/status and /gmail/disconnect routes are reused; no database migrations or backend application code changes needed. render.yaml and backend .env.example are included from the earlier patch only. Read AUTH_PATCH_README.txt for deployment requirements.

Routes: /profile, /settings, /account (settings alias). Profile: editable display name and read-only email. Settings: theme (browser-local), reset email, sign out, Gmail status/disconnect (also deletes OPAI send log), JSON export (file metadata only), legal/support links.

Permanent deletion intentionally omitted: existing DELETE /me ignores some external deletion failures and can succeed without deleting the Supabase identity. No custom avatar uploads or email edits added.

Verification: 3 Node auth destination tests passed; 5 edited JSX/JS files parsed with zero syntax diagnostics. Full npm/Vite build and live browser/backend/OAuth checks not run (npm dependencies not present).

Local verification: cd opai-react; npm ci; npm run build; node --test tests/auth-params.test.mjs. Then test login once, profile refresh/save, settings theme and reset email, export, sign out and cross-account isolation with two test users. Test Gmail disconnect only on an expendable test connection.
