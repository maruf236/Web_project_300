# Sarwar Weeks 4-5: how to add (delete this note before committing)
Unzip into the repo root. These 5 files REPLACE the old versions (your own files): app/__init__.py, app/config.py, app/errors.py, .env.example, README.md.
If you already changed them, copy only these: (a) the 3 blueprint lines in app/__init__.py, (b) MAX_CONTENT_LENGTH = 8 MB in config.py, (c) the HTTPException check at the top of _500 in errors.py, (d) the new lines at the end of .env.example.
1. Database: run migrations 007 and 008 (and 006 from Tamim).
2. Copy the new settings from `.env.example` into your `.env` (BKASH_MODE=mock for development).
3. Tests: `python -m unittest discover -s tests -v` (database tests skip without PostgreSQL).
4. Payments need Ali's Week 5 `booking_rules.py` (already in the repo if Week 5 was merged).
5. Schedule: `python -m app.jobs.dispatch_notifications` and `python -m app.jobs.reconcile_payments`.
