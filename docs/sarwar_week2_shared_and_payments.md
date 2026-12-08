# Frontend Week 2 - Sarwar (S4 finished, S5, S6)
## Shared tools for everyone (S4)
| File | What it gives the team |
|---|---|
| `src/shared/format.js` | `formatBdt`, `formatDateTime` (Bangladesh time), countdown helpers, `titleCase` |
| `src/shared/errors.js` | `friendlyError(e)`: turns backend codes (SEAT_TAKEN, PROVIDER_NOT_APPROVED ...) into plain messages |
| `src/shared/hooks.js` | `useApi(fn, deps)` for loading data (data, error, loading, reload) and `useCountdown(deadline)` |
| `src/shared/roles.js` | `isStudent`, `isProfessional`, `isStaff` for menus |
| `src/shared/layout/AppLayout.jsx` | Mobile menu button, role-aware links from each teammate's `xxxNav`, user name and log out |
| `src/shared/pages/Home.jsx` | Logged-in users go to `/dashboard` |
| `src/App.jsx` | Joins `authRoutes` (Tamim), `mapRoutes` (Ali) and `paymentRoutes` (Sarwar) |

## Payments (S5, S6): students only
| Screen | Path | Notes |
|---|---|---|
| Pay | `/pay/:bookingId` | Booking summary, final fare, seat-hold countdown, "Pay with bKash" (no cash option), expired-hold block |
| Result | `/payment/result?bookingId=` | Never trusts the URL: asks the server for the real payment state, checks every 3 s up to 10 times, handles confirmed / failed / refunded / still waiting / error |
| History | `/payments` | Table with status badges, receipt window with print |

The bKash backend is not built yet. The screens follow `docs/payments_api_contract.md`. Set `VITE_USE_MOCKS=true` in `.env` to try the whole flow with fake data.

## Tests
`format.test.js` (5), `paymentStatus.test.js` (2).

## Next (Week 3)
S7 Start Ride confirmation and GPS permission prompt, S8 live trip and end trip, S9 trip history.
