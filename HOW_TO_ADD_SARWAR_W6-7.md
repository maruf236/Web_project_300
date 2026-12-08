# Sarwar Weeks 6-7: how to add (delete this note before committing)
Unzip into the repo root. These files REPLACE your older versions (they are your own files and already include your Weeks 4-5 changes):
app/__init__.py, app/services/notifier.py, .env.example, README.md
If you changed them yourself since, copy only: the 4 new blueprint registrations in app/__init__.py, the 9 new events in notifier.py, and the 2 new lines at the end of .env.example.
1. Database: run db/migrations/009_sarwar_trips_cases.sql (after 004-008).
2. Add TRIP_MAX_HOURS and NO_SHOW_WINDOW_DAYS from .env.example to your .env (both optional).
3. First admin by hand: UPDATE users SET staff_role='admin' WHERE email='you@yourdomain';  then use /api/admin/users/<id>/role for everyone else.
4. Needs earlier packs already merged: Tamim's file_store.py (evidence upload), Ali's booking_rules.py, your own Week 4-5 files.
5. Tests (no database): python -m unittest discover -s tests -v      Database tests: python -m unittest tests.test_trips_cases_db -v
6. Schedule: python -m app.jobs.review_stale_trips (hourly) and python -m app.jobs.reactivation_notices (daily).
7. After adding any route, tell Tamim's check: python tests/rbac_scan.py --write
