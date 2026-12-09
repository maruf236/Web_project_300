# Week 7 - Tamim: Traceability (RTM) and Role-Access (RBAC) Review
Covers the schedule item "Audit the Requirements Traceability Matrix (AT-03 to AT-04) and ensure role RBAC compliance", plus a check that frontend and backend stay connected.

| Deliverable | File | What it does |
|---|---|---|
| RTM | `docs/13_W7_RTM.md` | every SRS requirement group -> code -> screens -> tests -> honest status; AT-01 to AT-18 table |
| RTM check | `tests/test_rtm_references.py` | fails if the matrix names a file or test that does not exist |
| RBAC matrix | `docs/12_W7_RBAC_Matrix.md` | generated list of all 56 routes: who may call each, extra rules, audit |
| RBAC scan | `tests/rbac_scan.py` | reads the route code (no database needed). Regenerate: `python tests/rbac_scan.py --write` |
| RBAC tests | `tests/test_rbac_matrix.py` (11) | every route needs login except 4 public ones; passenger endpoints are student-only; staff routes name their roles; protected actions need verified contact; no cash route (AT-09); payment start takes only a booking id (AT-10); every admin action is audited (FR-053); the document is up to date |
| Acceptance on the real API | `tests/test_acceptance_db.py` (5, needs PostgreSQL) | AT-02, AT-03, AT-04, AT-15 and the suspended-account answer, through the Flask test client |
| Frontend-backend contract | `tests/test_frontend_backend_contract.py` (3), `tests/test_response_shapes.py` (7) | every API call the screens make exists with the same method; trips, complaints, no-shows and payment history return exactly the fields the screens read |

## What the review found
- The access-rights scan passes on all 56 routes. The 4 public routes are register, verify-email, login and the bKash callback.
- Two frontend calls have no backend yet (password recovery, profile editing). They are listed on purpose in the contract test and the RTM; the test fails when they get built so the list stays honest.
- Not built (in the RTM as "Not built" or "Open"): match notifications (FR-015), encryption and backups (SEC-003/SEC-006), retention rules (SEC-007), load and recovery measurements (NFR), the admin and notification screens in the frontend.
- AT-01 (a full booking) has no automated test; it needs the database and the routing service (manual steps in `requests_week5.http`).

## Needs from teammates
These checks read ALL routes, so merge Sarwar's Weeks 6-7 files first. Any new route later: add it, run `python tests/rbac_scan.py --write`, and the tests tell you if a login or role check is missing.

## Limits (honest)
The scan proves the decorators are in place; the rules inside a function (for example "only the booking's owner") are checked by the database tests, which have not been run yet.
