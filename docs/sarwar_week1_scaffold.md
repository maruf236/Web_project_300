# Frontend Week 1 - Sarwar (S1, S2, S3, start of S4)
React 18 + Vite + Tailwind CSS + React Router. Everything shared lives in `src/shared`.

## What was built
| Task | Files | What it gives the team |
|---|---|---|
| S1 Scaffold | `package.json`, `vite.config.js`, `tailwind.config.js`, `postcss.config.js`, `index.html`, `src/main.jsx`, `src/App.jsx`, `.env.example` | `npm run dev` on port 5173; `/api` is proxied to Flask on port 4000, so no CORS setup is needed |
| S2 API client and auth | `src/shared/api/client.js`, `src/shared/auth/AuthContext.jsx`, `src/shared/auth/guards.jsx` | One `api()` function adds the login token and turns errors into `ApiError`. `useAuth()` gives user, login, logout. `RequireAuth`, `RequireRole`, `RequireContactVerified` guard pages |
| S3 UI kit | `src/shared/ui/*` | Button, TextField, SelectField, Checkbox, RadioGroup, Alert, Spinner, Toasts, Card, Modal, DataTable. Labels, error text and aria attributes are built in |
| S4 (started) | `src/shared/layout/AppLayout.jsx`, `src/shared/pages/*` | Header with role-aware menu, skip link, footer, Home placeholder, 403 and 404 pages |

## How a teammate adds a screen
1. Create the page inside your own folder, for example `src/features/offers/PublishOffer.jsx`.
2. Add one entry to YOUR `routes.jsx` (`{ path, element }`) and, if it needs a menu link, to your `xxxNav` array.
3. Do not edit `App.jsx` or `src/shared` without telling Sarwar. To change the UI kit, ask him.
4. Call the backend only through `get`, `post`, `patch` from `src/shared/api/client.js`.

## Security notes
- The login token is kept in `sessionStorage` (cleared when the tab closes) and sent as `Authorization: Bearer`. It is never put in a URL.
- A 401 reply on a request that had a token logs the user out automatically.
- Route guards only improve the experience. The backend decides what is really allowed.

## Tests
`npm test` runs `src/shared/api/client.test.js` (5 tests: token header, error mapping, 401 handling, network error, JSON body).

## Not done yet (Week 2 and later)
Role-based menu items for every feature, notifications badge, full dashboard layout, toast usage in screens.
