# RIDEVAI frontend (React + Vite + Tailwind)

Needs Node.js 18 or newer.
```
cd frontend
npm install
copy .env.example .env      (Mac/Linux: cp .env.example .env)
npm run dev                 -> http://localhost:5173
npm test                    -> unit tests (no browser needed)
```
Start the Flask backend too (`python run.py`, port 4000). Vite forwards `/api` to it.

Pages (Weeks 1-2): `/` Home, `/register`, `/verify-email`, `/login`, `/verify-phone`, `/recover`, `/dashboard`, `/profile`, `/verification`,
`/offers`, `/offers/new`, `/search`, `/pay/:bookingId`, `/payment/result`, `/payments`, `/map-demo`.
Try the payment screens before the bKash backend exists: set `VITE_USE_MOCKS=true` in `.env`.
See `FRONTEND_OWNERSHIP.md` and `docs/`.
