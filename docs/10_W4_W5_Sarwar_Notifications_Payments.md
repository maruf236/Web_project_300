# Weeks 4-5 - Sarwar: Notifications Engine and bKash Payments
Covers FR-029, FR-032..FR-035, FR-042, FR-043, NFR-005, UC-011, AT-09, AT-10, AT-11.

## Week 4: notifications
`app/services/notifier.py`. `notify(cur, user_id, event, **vars)` writes one row per channel in the existing `notifications` table:
- `in_app` is stored as sent and shown in the notification centre. `email` and `sms` are stored as **queued** and sent by `python -m app.jobs.dispatch_notifications` (run it every minute with cron / Task Scheduler; `--every 30` loops).
- Email uses SMTP when `NOTIFY_MODE=smtp` (settings in `.env.example`), otherwise it is only logged. **No SMS provider is approved yet (FR-043), so SMS is only logged.** Replace `send_sms()` when one is chosen.
- Failed sends are retried up to 5 times and the error is kept in `last_error`.

Events wired in now: `verification.verified|rejected|reverification_required` (Tamim), `booking.created` (Ali), `booking.confirmed`, `payment.confirmed|failed|refund_pending` (payments). `booking.cancelled` is written by Ali's cancel code.

| Endpoint | Purpose |
|---|---|
| `GET /api/notifications` | my in-app notifications: `{unreadCount, items:[{id, event, title, body, createdAt, read}]}` |
| `POST /api/notifications/read` | mark `{ids:[...]}` or all of mine as read |

## Week 5: bKash (Tokenized Checkout, API v1.2.0-beta)
Flow: student books (seat held 10 min) -> `POST /api/payments/bkash/create` -> browser goes to bKash -> bKash sends the browser to `GET /api/payments/bkash/callback` -> the **server** executes and queries the payment with bKash -> booking confirmed -> browser is redirected to the frontend `/payment/result?bookingId=...`.

| Endpoint | Who | Notes |
|---|---|---|
| `POST /api/payments/bkash/create` | verified student | body `{booking_id}`. Amount = the booking fare stored on the server. Reply `{attemptKey, bkashURL}` (matches the frontend contract) |
| `GET /api/payments/bkash/callback` | bKash (browser, no login) | the URL status is only a hint; bKash's own answer decides |
| `GET /api/payments/status?booking_id=` | the student | `{state, amountBdt}`; confirmed beats other attempts |
| `GET /api/payments/mine` | the student | payment history with receipt reference |
| `POST /api/payments/reconcile` | payment_reviewer, admin | re-check payments that never got a callback |

Rules enforced: bKash only, no cash (AT-09); typed transaction IDs are never accepted (AT-10); the amount and invoice bKash reports must match ours; **duplicate callbacks create one payment** (the attempt row is locked, so the second callback only sees "already", AT-11); a booking can be paid once (unique database rule); a zero fare (FR-031) confirms the booking without calling bKash.
Money received but booking not confirmed (hold expired, booking cancelled, or paid twice) is flagged `needs_refund = true` and the student is notified. The refund itself and its policy are open (OR-03); the admin screen for them is Week 7.
Reconciliation: `python -m app.jobs.reconcile_payments` (every few minutes) re-checks stale payments. Attempts unpaid after 24 h are closed as failed: **ask bKash how long a session lives and change `max_age_hours`.**

## Try it without bKash credentials
Set `BKASH_MODE=mock` in `.env`. The fake gateway sends the browser straight back to the callback with success, so the whole flow works. For sandbox or live set `BKASH_MODE=sandbox|live` and `BKASH_APP_KEY`, `BKASH_APP_SECRET`, `BKASH_USERNAME`, `BKASH_PASSWORD` (from bKash merchant onboarding). `PUBLIC_BACKEND_URL` must be an address bKash can redirect the browser to, and it must be registered with bKash.

## Shared-file edits (Sarwar's own files)
- `app/__init__.py`: registers the verification, notifications and payments blueprints.
- `app/config.py`: upload limit 1 MB -> 8 MB (documents).
- `app/errors.py`: HTTP errors such as 405 and 413 keep their real status instead of becoming 500.
- `.env.example`: new settings. `README.md`: migration order.

## Files
`app/services/notifier.py`, `bkash_client.py`, `payment_rules.py`, `payment_flow.py`; `app/routes/notifications.py`, `payments.py`; `app/jobs/` (3 job files); `db/migrations/007_sarwar_notifications.sql`, `008_sarwar_payments.sql`; tests `test_notifier.py` (7), `test_payment_rules.py` (8, no database), `test_payment_db.py` (4, AT-11 with 10 simultaneous callbacks, needs PostgreSQL).

## Limits (honest)
- bKash calls were written from the public API description and the community clients. **They have never been run against bKash.** Check every URL, field and status code against the current merchant documentation and test in the sandbox before going live.
- No encryption at rest, HTTPS setup or production deployment yet (Week 8).
