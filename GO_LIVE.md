# RIDEVAI: go-live guide

## What was fixed in this copy
1. **Restored 41 files that were lost in Git merges** (still in history): `app/routes/offers.py`, `app/services/{matching,routing,__init__}.py`, `db/schema.sql`, `db/migrations/004_*.sql`, `src/main.jsx`, `src/index.css`, `src/shared/{api,auth,ui}/*`, `src/features/trips/*`, `src/features/complaints/*`, old docs. Without them neither the backend nor the frontend could start.
2. **Wrote 6 missing auth files** (never committed by anyone): `GuestOnly.jsx`, `VerifyEmailPage.jsx`, `VerifyPhonePage.jsx`, `RecoveryPage.jsx`, `authApi.js`, `validators.js`.
3. **Moved `frontend/src/features/*` into `src/features/*`** (Vite only builds `src/`). Tests updated for the new path.
4. Restored the newer `client.js`, `AuthContext.jsx`, `Fields.jsx`, `ui/index.js` (file upload and suspended-account support).
5. Connected **Trips** and **Complaints** screens in `src/App.jsx` (they were never routed).
6. Registration email now goes through the SMTP sender and contains a clickable verify link.
7. `run.py` no longer starts with `debug=True`; added `.env.example`, `Procfile`, `public/_redirects`, `scripts/setup_db.sh`; fixed `.gitignore`.

Verified: `vite build` passes, 96 frontend tests pass, 144 backend tests pass (36 DB tests skipped: no PostgreSQL available when checking).

## Still needed before real users
- **`.env` was empty.** Fill it from `.env.example`. Set a new `JWT_SECRET`.
- **Database**: needs PostgreSQL **with PostGIS + pgcrypto**. Run `DATABASE_URL=... bash scripts/setup_db.sh` once, then `python tests` DB tests locally to confirm. Then `UPDATE users SET staff_role='admin' WHERE email='you@...';`
- **Email**: set `NOTIFY_MODE=smtp` and the `SMTP_*` values, or nobody can verify their email.
- **SMS/OTP**: no provider is wired (`send_sms` only logs), so phone verification cannot work for real users until you add one (for example a Bangladesh SMS gateway).
- **Password recovery**: `POST /api/auth/recover` does not exist in the backend; the page shows "not available yet".
- **bKash**: stays `sandbox` until you have live credentials; `PUBLIC_BACKEND_URL` must be the public HTTPS backend URL.
- **Uploaded ID documents** live in `STORAGE_DIR`: mount a persistent disk, or they vanish on every redeploy.
- **Background jobs** (cron, every few minutes/hourly): `python -m app.jobs.dispatch_notifications`, `reconcile_payments`, `expire_verifications`, `review_stale_trips`, `reactivation_notices`.
- Rate limiter uses in-memory storage; with 2 workers limits are per worker. Fine to start, use Redis later.

## Deploy (example: Render/Railway-style host)
**Backend (Web Service)**: build `pip install -r requirements.txt`; start = `Procfile`. Env vars from `.env.example`, with `CORS_ORIGIN` and `FRONTEND_URL` = your frontend URL.
**Frontend (Static Site)**: build `npm ci && VITE_API_URL=https://YOUR-BACKEND-URL npm run build`; publish `dist`. `public/_redirects` makes page refreshes work (on Vercel use a rewrite of `/(.*)` to `/index.html`).
Check `https://YOUR-BACKEND-URL/health` returns `{"ok": true}`.
