# OPAI Student Passport

Additive module on top of Research Studio release. Existing feature APIs, payment, membership, KARNA, and Resume Lab UI are preserved. Existing account deletion/export endpoints are extended to include Passport.

## Deployment
1. Run `opai-backend/supabase/migrations/0008_student_passports.sql` in Supabase SQL Editor after 0007. Server-only table with RLS enabled and no anon/authenticated direct privileges. The backend uses its existing privileged database session for this table and filters private operations by verified user UUID.
2. Keep all existing Render environment values. `STUDENT_PASSPORT_ENABLED=true` (default); set false to disable public views and new edits. Ensure `FRONTEND_URL` equals the canonical frontend origin (e.g. `https://opai.live`) for QR generation. New Python dependency: qrcode 8.2 (SVG, no image hosting required). Deploy backend before frontend.
3. From `opai-react`: `npm ci`, `npm run build`. Commit and deploy after success. Preserve private `.env` files and the existing `.git` directory. Do not add secrets to Git.
4. Open `/passport`, create a draft, import selected suggestions, preview and explicitly publish to `/u/<handle>`. Check the URL in an incognito browser, test QR and print, edit draft without republishing, then unpublish and check that the URL returns unavailable. Test with a second account and verify collisions, membership theme gating and export/delete.

## Scope and limitations
- Draft and published snapshot are separate; public response is a whitelist of portfolio fields. No live private record joins on public routes. No public directory or automatic publishing. Public data is still accessible to anyone knowing the URL and can be copied. `noindex` is not an access restriction. Handles are released when changed/unpublished/deleted and may be reused; warn recipients of outdated links.
- Import suggestions from Resume Lab (headline, skills and education) and Project Studio (project names), selected by the student. Research entries, work experience and certifications are manually added; no credential verification. No external AI calls, no object storage, no separate paid service. Existing public resume links may be added manually; private uploads are not exposed.
- Classic theme on all plans; Midnight and Paper can be published by Pro/Pro+ or during beta with membership enforcement off. Published themes remain visible after downgrade, but a new publish requires an eligible plan or Classic.
- No profile analytics or AI profile coaching in this release. PDF via browser print. QR generated locally by backend from configured frontend URL.
- Tests use SQLite and mocked authentication; real Supabase, Render and Vercel require staging verification. npm offline install blocked by uncached yallist dependency; full production build not verified.
