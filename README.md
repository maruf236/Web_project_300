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

Pages (Weeks 1-3): `/` Home, `/register`, `/verify-email`, `/login`, `/verify-phone`, `/recover`, `/dashboard`, `/profile`, `/verification`,
`/offers`, `/offers/new`, `/search`, `/book/:offerId`, `/bookings`, `/pay/:bookingId`, `/payment/result`, `/payments`,
`/verification/upload`, `/rider`, `/officer`, `/trips`, `/trips/start/:bookingId`, `/trips/:tripId`, `/complaints`, `/map-demo`.
Try the payment screens before the bKash backend exists: set `VITE_USE_MOCKS=true` in `.env`.
See `FRONTEND_OWNERSHIP.md` and `docs/`.

The backend for trips, GPS and complaints is not built yet. Try those screens with `VITE_USE_MOCKS=true`. Everything else talks to the real backend (see `docs/`).
