# Weeks 6-7 - Sarwar: GPS and Trips, Admin, Audit, Complaints, Suspension
Covers FR-036..FR-053, UC-012..UC-018, AT-13, AT-14, AT-16, AT-17, AT-18. The replies match the frontend screens exactly (`tests/test_response_shapes.py` and `tests/test_frontend_backend_contract.py` check it).

## Week 6: trips and GPS (`/api/trips`)
| Method | Path | What it does |
|---|---|---|
| POST | `/start` | `{booking_id, lon?, lat?}`. Only the student or provider of a **confirmed** booking. Creates the trip; the same call again returns the same trip. A missing or blocked GPS never stops it (FR-038) |
| POST | `/<id>/location` | `{lon, lat, recorded_at}`. Stores one GPS point. The same `recorded_at` is stored once, so retries are harmless (FR-039). 400 if outside Bangladesh or too old/new; 409 when the trip is no longer in progress |
| POST | `/<id>/end` | `{lon?, lat?}`. Either person. Completes the trip, stores the distance when GPS points exist, and sets the booking to `completed`. Ending twice is harmless. A late end also finishes a "Review Required" trip |
| GET | `/<id>` and `/mine` | only the two people of the booking see a trip (everyone else gets 404) |

- Distance comes from the provider's phone points when it sent at least two, otherwise from the other phone. No distance is stored without enough points.
- **Browser closed / forgotten end (FR-039, FR-040):** the trip and its points are never deleted. An open trip with no end and no GPS point for `TRIP_MAX_HOURS` (12, proposed) becomes **Review Required**. This runs when someone reads their trips and in `python -m app.jobs.review_stale_trips` (hourly). Both people are notified.
- Notifications: trip started, completed, needs review.

## Week 7: complaints, no-shows, suspension, admin
**People** (`/api/complaints`, `/api/no-shows`): send a complaint; report a no-show (multipart with optional evidence file); the reported person responds; a confirmed decision can be appealed once within 7 days (proposed).
**Rules (`case_rules.py`):** a cancellation is never a no-show; a no-show needs a confirmed booking, a passed departure time and no started trip; one report per booking; an accusation alone is never decided early: an officer can decide only after the response, after 48 hours without one, or on an appeal (FR-048); officers cannot decide cases they are part of.
**Suspension (FR-049):** three confirmed no-shows inside 90 days (OR-05 is open: `NO_SHOW_WINDOW_DAYS`) that were not already used suspend the person for two months. If an appeal overturns one of them the suspension is lifted and the others count again. A suspended person gets `403 SUSPENDED` on every request (the frontend shows the banner). `python -m app.jobs.reactivation_notices` (daily) sends the "active again" notice.
**Admin (`/api/admin`, see `docs/14_admin_api_contract.md`):** roles, suspend and reactivate, complaint and no-show decisions, read-only cancellations, payments needing a refund, summary report, audit log viewer. Every action is audited and each role gets only its own actions (`docs/12_W7_RBAC_Matrix.md`).

## New and changed files
New: `app/routes/trips.py`, `complaints.py`, `admin.py`; `app/services/trip_rules.py`, `trip_service.py`, `case_rules.py`, `case_service.py`; `app/jobs/review_stale_trips.py`, `reactivation_notices.py`; `db/migrations/009_sarwar_trips_cases.sql`; tests `test_trip_rules.py` (7), `test_case_rules.py` (10), `test_trips_cases_db.py` (8, needs PostgreSQL). Changed (your own files): `app/services/notifier.py` (9 new events), `app/__init__.py` (4 route registrations), `.env.example`, `README.md`.

## Limits (honest)
- The database test files were never run here (no PostgreSQL). Run `python -m unittest tests.test_trips_cases_db -v` once.
- Evidence files are not shown to the reported person; they see the reporter's text.
- The admin screens do not exist yet (frontend Week 4); the API is ready for them.
- Window, response and appeal times (90 days, 48 hours, 7 days) and the 12-hour trip limit are PROPOSED values for the supervisor to approve.
