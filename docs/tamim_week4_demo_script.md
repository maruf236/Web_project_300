# Final demo script (T14) - RIDEVAI
Owner: Tamim. About 15 minutes. Every step names the screen and the backend call, so if something fails you know where to look.

## Before the demo (once)
1. PostgreSQL + PostGIS running, `db/schema.sql` and migrations 004 to 009 loaded.
2. Backend `.env`: `BKASH_MODE=mock` (fake gateway, no real money), `NOTIFY_MODE=log`. Start it: `python run.py`.
3. `python scripts/seed_demo.py` (creates the accounts below, password `DemoPass#2026`).
4. Frontend: `cd frontend`, `npm install`, `npm run dev`, open http://localhost:5173. Use two browser profiles (or one normal and one private window) so two people can be logged in at once.
5. Allow location in the browser. The phone or laptop must be able to give a location (a laptop uses Wi-Fi).

| Account | Role in the demo |
|---|---|
| `student@demo.metrouni.edu.bd` | passenger |
| `rider@demo.metrouni.edu.bd` | approved student rider (provider) |
| `provider@demo-company.com` | approved professional rider (provider only) |
| `officer@demo-company.com` | verification officer |
| `cases@demo-company.com` | complaint officer |
| `finance@demo-company.com` | payment reviewer |
| `admin@demo-company.com` | administrator |

## Scenes
| # | Who | Do this | You should see | Calls |
|---|---|---|---|---|
| 1 | Visitor | Open the site, then "How it works" | landing page and the rules (BDT 10/km, 1 km, 80%, bKash only) | none |
| 2 | New person | Register a NEW student with a `.edu.bd` email. Copy the email token and the phone code from the backend terminal | email token and OTP accepted, dashboard shows 67% | `/api/auth/register`, `/verify-email`, `/otp/*` |
| 3 | New student | Verification, upload NID, student ID and enrolment | each shows "Pending review" (upload never approves) | `/api/verification/documents` |
| 4 | Officer | Review documents, claim, preview, approve all three | student's identity becomes Verified, the student gets a notification (red badge) | `/api/verification/queue`, `/claim`, `/review` |
| 5 | Rider | My offers, Service ON, then Publish offer: draw a route on the map, pick a time, fare | offer appears in "My offers" | `/api/offers/service`, `/api/offers` |
| 6 | Student | Find a ride: draw a route inside the rider's route | the offer with match %, road distance and the fare for YOUR part of the trip | `/api/rides/search` |
| 7 | Student | Book this ride, confirm, Pay with bKash | booking summary, 10-minute hold timer, payment result "Paid" | `/api/bookings`, `/api/payments/bkash/*` |
| 8 | Rider + Student | My bookings, Start ride, wait for a GPS update, End ride | trip in progress with timer, then Completed with distance, in My trips | `/api/trips/*` |
| 9 | Student | Complaints: report a problem | appears in "My complaints" | `/api/complaints` |
| 10 | Complaint officer | Admin, Complaints, decide with an outcome | the student is notified | `/api/admin/complaints` |
| 11 | Admin | Admin, Reports, then Audit log | counts, and every action above with who/when/why | `/api/admin/reports/summary`, `/audit` |

## If something goes wrong
| Symptom | Likely cause | Fix |
|---|---|---|
| Every page says "Cannot reach the server" | backend not running, or not on port 4000 | start `python run.py`; check http://localhost:4000/health |
| Login works, then red "account suspended" banner | the account is suspended | log in as admin, Admin, People, Reactivate |
| Search shows no rides | rider Service is OFF, the route is not inside the rider's route, the time window does not include the departure, or the rider is within 1 km by road | turn Service ON; draw the student route along the rider's route |
| Search says routing unavailable | the OSRM routing server is unreachable (needs internet) | check the internet connection |
| "Pay with bKash" fails | `BKASH_MODE` is not `mock` | set it in `.env` and restart the backend |
| Trip shows "No GPS signal" | the browser has no location | allow location in the address bar |
| Nothing appears in notifications | the action was by the same person | notifications go to the OTHER person |

## Limits (honest)
Never rehearsed here: run the whole script once before presenting. Email and SMS are only printed in the backend terminal.
