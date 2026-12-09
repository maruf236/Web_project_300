# Trips, GPS and complaints API contract (for Sarwar's backend Weeks 6-7)
The frontend screens are written against this. Build the backend to match, or change `tripsApi.js` / `complaintsApi.js`. All endpoints need a login token; a user sees only their own records (FR-041). Tables already exist: `trips`, `gps_points` (unique on trip + recorded_at), `complaints`, `no_shows`.

## Trips
| Method | Path | Body | Reply |
|---|---|---|---|
| POST | `/api/trips/start` | `{booking_id, lon?, lat?}` | trip. Only for a `confirmed` booking of the caller; calling it again returns the same trip |
| GET | `/api/trips/<id>` | - | trip |
| POST | `/api/trips/<id>/location` | `{lon, lat, recorded_at}` (ISO time from the phone) | `{ok:true}`. Duplicate `recorded_at` for the same trip must be ignored, not an error (FR-039) |
| POST | `/api/trips/<id>/end` | `{lon?, lat?}` | trip with `state` `completed` or `review_required` |
| GET | `/api/trips/mine` | - | `[trip]` |

trip = `{ id, bookingId, state: in_progress|completed|review_required|cancelled, startedAt, endedAt, origin, destination, actualDistanceKm, fareBdt, paymentState, myRole: student|provider }`

## Complaints and no-shows
| Method | Path | Body | Reply |
|---|---|---|---|
| GET | `/api/complaints/mine` | - | `[{id, bookingId, kind, details, status, createdAt, outcome}]` |
| POST | `/api/complaints` | `{booking_id?, kind: safety|behaviour|payment|other, details}` | complaint |
| GET | `/api/no-shows/mine` | - | `[{id, bookingId, myRole: reporter|accused, status, details, createdAt, canRespond, canAppeal, decision}]` |
| POST | `/api/no-shows` | multipart: `booking_id`, `details`, optional `file` (PDF/JPEG/PNG, 5 MB) | report. Only for a confirmed booking (FR-046) |
| POST | `/api/no-shows/<id>/respond` | `{text}` | `{ok:true}` |
| POST | `/api/no-shows/<id>/appeal` | `{text}` | `{ok:true}` |

no-show `status`: `reported`, `responded`, `under_review`, `confirmed`, `dismissed`, `appealed`. Three confirmed no-shows cause a suspension (FR-049, window OR-05 is open); the backend already answers a suspended account with `403 {code: "SUSPENDED"}` on every call, which the frontend turns into the banner.
