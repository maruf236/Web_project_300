# Tamim Weeks 4-5: how to add (delete this note before committing)
All files are NEW. Unzip into the repo root.
1. Needs Sarwar's pack first: `notifier.py`, `app/jobs/__init__.py`, and his edits to `app/__init__.py`, `config.py`, `errors.py`.
2. Database: run `db/migrations/006_tamim_verification.sql` (and 007 from Sarwar).
3. Tests (no database): `python -m unittest tests.test_verification_rules -v`
4. Add `instance/` to `.gitignore`.
5. `git add .` -> `git status` (only your files) -> commit -> push your own branch.
