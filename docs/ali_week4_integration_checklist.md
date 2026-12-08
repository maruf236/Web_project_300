# Integration fixes and final check (A13)
Owner: Ali. One page showing that every screen is connected to a real backend endpoint, and what was fixed in Week 4.

## How to run every automatic check
`python -m unittest discover -s tests -v` (backend, no database needed for most) and `cd frontend && npm test`.
The files that keep frontend and backend joined: `tests/test_frontend_backend_contract.py` (every call exists, same method) and `tests/test_response_shapes.py` (the fields the screens read exist). Admin menu roles are checked against the backend by `tests/test_menu_roles.py`.

## Screen to endpoint map
| Screens | Endpoints | Backend file |
|---|---|---|
| Register, verify, login, OTP | `/api/auth/*` | `app/routes/auth.py` |
| Dashboard, profile | `/api/auth/me`, `/api/bookings/mine`, `/api/offers/mine` | `auth.py`, `bookings.py`, `offers.py` |
| Verification, rider, officer | `/api/verification/*` | `verification.py` |
| Offers, Service ON/OFF, location | `/api/offers/*`, `/api/rides/provider-location` | `offers.py`, `search.py` |
| Search, booking | `/api/rides/search`, `/api/bookings/*` | `search.py`, `bookings.py` |
| Payments | `/api/payments/*` | `payments.py` |
| Trips | `/api/trips/*` | `trips.py` |
| Complaints, no-shows | `/api/complaints/*`, `/api/no-shows/*` | `complaints.py` |
| Notifications | `/api/notifications*` | `notifications.py` |
| Admin | `/api/admin/*` | `admin.py` |

## Fixed this week
| Problem | Fix |
|---|---|
| The Service ON/OFF panel could not know the real state | `/api/auth/me` now returns `riderStatus` and `serviceOn`; the panel starts from them and refreshes after each change |
| Booking failures were small red boxes | one screen per failure code, each saying what happened to the money and what to do next. A test fails if the backend adds a code without a screen |
| The public pages could drift from the rules | the numbers on the pages are compared with the backend constants by a test |
| A notification could lead nowhere | a test checks that every event the backend sends has a screen to open |
| Admin menu and backend roles could disagree | a test compares them role by role |

## Still open (not integration mistakes)
Password recovery and profile editing have no backend yet (listed in the contract test on purpose). The demo needs the manual QA table in `docs/ali_week4_qa_checklist.md` filled in.
