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

Pages in Week 1: `/` Home, `/register`, `/verify-email`, `/login`, `/verify-phone`, `/recover`, `/map-demo`.
See `FRONTEND_OWNERSHIP.md` and `docs/`.
