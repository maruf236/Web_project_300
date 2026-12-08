# Payments API contract (for Sarwar's bKash backend, Week 5)
The frontend payment screens are already written against these endpoints. Build the backend to match, or tell Sarwar what to change in `src/features/payments/paymentsApi.js`.

| Method | Path | Body / query | Reply |
|---|---|---|---|
| POST | `/api/payments/bkash/create` | `{ "booking_id": "<uuid>" }` | `{ "attemptKey": "...", "bkashURL": "https://..." }` (user is sent to bKash) |
| GET | `/api/payments/status?booking_id=<uuid>` | - | `{ "state": "initiated|confirmed|failed|refunded", "amountBdt": "40.00" }` |
| GET | `/api/payments/mine` | - | `[{ id, bookingId, amountBdt, currency, state, createdAt, origin, destination, gatewayPaymentId }]` |

Rules the screens already follow: only bKash (no cash option); the return URL is never trusted, the screen asks `/status`; after a booking is paid the backend must call `booking_rules.confirm_booking()`; the bKash callback should redirect the browser to `/payment/result?bookingId=<uuid>`.
Try the flow without a backend: set `VITE_USE_MOCKS=true` in `.env`.
