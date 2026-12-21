OPAI PROFILE DETAILS UPDATE
Apply AFTER OPAI-account-profile-patch.zip (which introduced /profile and /settings).
Extract into your existing project root. Merge any changes you made to the same files since that patch.

Menu > More: Feedback | Home page | Profile | Log out.
Profile includes editable display name (separate existing Save profile button), read-only account email, optional personal, education and career fields (Save details button), and existing Settings navigation.

Data: uses GET /data and PUT /data/opai-profile-details-v1, under the authenticated account; no new migration required. This key is excluded from the generic local-storage sync to avoid stale overwrites. No automatic population or sharing with professors. Details are included in the existing /me/export response. No new account deletion, authentication or email-change logic.

Verification: 3 profile-validation unit tests passed. All 6 modified/new JS/JSX source files passed TypeScript syntax parsing. No full Vite build or deployed browser/API test performed.
Run npm run build from opai-react and check saving details, refresh, account switching, dark mode and mobile layout before deployment.
