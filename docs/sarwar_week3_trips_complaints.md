# Frontend Week 3 - Sarwar (S7, S8, S9, S10)
**The backend for trips, GPS and complaints is NOT built yet** (Sarwar's backend Weeks 6-7). These screens follow `docs/trips_complaints_api_contract.md` and can be tried now with `VITE_USE_MOCKS=true` in `.env` (fake data in this browser tab).

| Task | Screen | Path |
|---|---|---|
| S7 | Start Ride confirmation + GPS permission prompt | `/trips/start/:bookingId` (button "Start ride" on a confirmed booking) |
| S8 | Live trip, End ride, Review Required, recovery | `/trips/:tripId` |
| S9 | Trip history (own trips only) | `/trips` |
| S10 | Complaints, no-show report, respond, appeal | `/complaints` |
| S10 | Suspension banner | shown on every page by the layout |

## Rules shown
- A trip starts only from a **confirmed** booking, and only when someone presses Start. GPS alone never proves boarding (FR-036, FR-037). Location is optional: if blocked, the ride still starts but no route is recorded (FR-038).
- Live trip: a location point every 15 seconds (proposed, OR-08 is open). Points are stamped with the phone's GPS time so a re-sent point is never a duplicate. If the network drops the points wait in the browser and are sent later, in order (FR-039).
- Closing the browser does not delete the trip: open `/trips/<id>` again and tracking resumes, sending any points that were waiting.
- End ride asks for confirmation. If the end is never confirmed the trip shows "Review required" (FR-040).
- No-show: only for confirmed bookings (a cancellation is never a no-show, FR-046), with optional evidence; the other person can respond and an adverse decision can be appealed (FR-047). The backend decides who may respond or appeal (`canRespond`, `canAppeal`).
- Suspended accounts: the backend answers every request with `SUSPENDED`; the app then logs out and shows a red banner until the next successful login.

## Shared changes (all backward compatible, `src/shared`)
`client.js`: file uploads (FormData), `apiBlob()` to download protected files with the token, suspended handler. `AuthContext.jsx`: `suspended` flag. `AppLayout.jsx`: banner. `ui/Fields.jsx`: `TextAreaField`. `App.jsx`: trips and complaints routes. `client.test.js`: 4 more tests.

## Files
`trips/`: `tripRules.js`, `tripsApi.js`, `StartRidePage.jsx`, `LiveTripPage.jsx`, `TripHistoryPage.jsx`, `routes.jsx`, `tripRules.test.js` (7 tests). `complaints/`: `complaintRules.js`, `complaintsApi.js`, `ComplaintsPage.jsx`, `routes.jsx`, `complaintRules.test.js` (5 tests).

## Not done / limits
- Never opened in a browser here. GPS tracking needs a real phone or a browser that can share location; test it outdoors or with browser developer tools.
- Web pages cannot track location reliably when the browser is closed or the phone locks the screen (an SRS constraint). The screens say so.
