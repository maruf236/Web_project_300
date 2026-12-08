# Admin API contract (for the frontend admin console, frontend Week 4: S11 and S12)
Base `/api/admin`. Every call needs a login token and one of the staff roles shown. All replies are JSON. Each state-changing call writes the audit log.

| Method | Path | Roles | Body / query | Reply |
|---|---|---|---|---|
| GET | `/users?email=part` | admin | at least 2 letters | `[{id, fullName, email, category, staffRole, identityStatus, suspendedUntil}]` (20 max) |
| POST | `/users/<id>/role` | admin | `{staff_role: none\|verification_officer\|complaint_officer\|payment_reviewer\|admin}` | `{ok, staffRole}`. Not your own account |
| POST | `/users/<id>/suspend` | admin | `{days: 1-365 (default 60), reason}` | `{ok, suspendedUntil}`. Not yourself |
| POST | `/users/<id>/reactivate` | admin | - | `{ok}` or 409 `NOT_SUSPENDED` |
| GET | `/complaints?status=open\|resolved\|dismissed\|all` | complaint_officer, admin | - | `[{id, bookingId, kind, details, status, outcome, createdAt, reporter}]` |
| POST | `/complaints/<id>/decide` | complaint_officer, admin | `{status: resolved\|dismissed, outcome}` | `{id, status}` |
| GET | `/no-shows?scope=review\|all` | complaint_officer, admin | review = ready for a decision | `[{id, bookingId, status, trip, details, response, appeal, hasEvidence, reporter, accused, createdAt, decidedAt, decision}]` |
| GET | `/no-shows/<id>/evidence` | complaint_officer, admin | - | the evidence file (needs the token: download as a blob). Audited |
| POST | `/no-shows/<id>/decide` | complaint_officer, admin | `{decision: confirmed\|dismissed, note}` | `{id, status, suspended?, reactivated?}`. Three counted confirmations suspend the person for two months |
| GET | `/cancellations` | complaint_officer, admin | - | `[{id, cancelledAt, cancelledBy: student\|provider\|system, reason, trip, departureAt}]` (read only) |
| GET | `/payments/needs-refund` | payment_reviewer, admin | - | `[{id, bookingId, amountBdt, state, bkashTrxId, createdAt, trip, student, email}]` |
| POST | `/payments/<id>/refunded` | payment_reviewer, admin | `{reference}` | `{ok}`. Records a refund paid by hand |
| GET | `/reports/summary` | admin | - | counts: users, offers, bookings, trips, complaints, noShows, payments |
| GET | `/audit?limit=50&before=<id>&action=prefix` | admin | limit max 200 | `[{id, actorId, actor, action, recordType, recordId, reason, at}]` newest first |

Document review (verification officers) is in `/api/verification/*` (see `docs/09_W4_W5_Tamim_Verification.md`). Error answers are `{error, code}`; a suspended person gets `403 {code: "SUSPENDED"}` on every call.
