# Frontend Week 3 - Ali (A8, A9)
Both screens use REAL backend endpoints (`/api/bookings/*`, backend Week 5, with the Week 6 fare).

| Task | Screen | Path | Backend |
|---|---|---|---|
| A8 | Booking summary and confirm | `/book/:offerId` | `POST /api/bookings/preview`, `POST /api/bookings` |
| A9 | My bookings (as student and as provider), pay, start ride, cancel | `/bookings` | `GET /api/bookings/mine`, `PATCH /api/bookings/<id>/cancel` |

## Flow
Search -> **Book this ride** -> summary (provider, route, time, 1 seat, route match, road distance, **final fare**, bKash only, 10-minute hold) -> **Confirm** -> `/pay/<bookingId>` (Sarwar's payment screen) -> confirmed -> **Start ride** (`/trips/start/<id>`).

## Rules shown (and enforced again by the backend)
- The summary comes from the server (`/preview`), so the fare shown is exactly the fare booked (Week 6 fare engine). The route that was searched is carried to this page; opening it directly or reloading sends you back to search.
- Booking sends an `Idempotency-Key`, so a double click books once. Backend errors become plain messages with a link: seat taken, no longer matches, offer unavailable, already booked.
- My bookings: a pending booking shows a live "pay within mm:ss" countdown and a Pay button until the hold ends; a booking whose hold ran out shows "Payment time ran out".
- Cancel needs a reason (3 to 500 characters). A provider is warned that cancelling a booking withdraws the whole offer and assigns no replacement (FR-045). A cancellation is never a no-show (FR-046).
- Search results now have a working **Book this ride** button.

## Files
`bookings/`: `bookingRules.js`, `bookingsApi.js`, `BookingPage.jsx`, `MyBookingsPage.jsx`, `routes.jsx`, `bookingRules.test.js` (7 tests). Updated: `search/SearchPage.jsx`, `map/routes.jsx` (now also collects the bookings routes).

## Not done / limits
- Never opened in a browser here; run it once.
- A booking detail page and "start ride" are only reachable from the list; trips are Sarwar's.
