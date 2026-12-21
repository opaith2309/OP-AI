# Resume Lab — integrated backend

The existing Resume Lab visual structure is retained. Cloud autosave, private workspace/version APIs, server analysis in the original score cards, document extraction, DOCX/TXT exports and optional KARNA review/rewrite/tailoring are connected. See `UPDATE_README.md` and `opai-backend/docs/RESUME_LAB.md` for setup and verification.

Before deployment, apply migration 0005, verify the backend and run a full local Vite production build. Paid subscriptions and real provider integration still need deployment verification.

Resume designs: five single-column layouts (Classic, Modern, Minimal, Elegant, Compact) for screen, print and Word. See the Layouts section of `opai-backend/docs/RESUME_LAB.md`. Deploy the backend first.
