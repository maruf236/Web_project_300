# Access-rights matrix (RBAC)

Generated from the route code by `python tests/rbac_scan.py --write`. `tests/test_rbac_matrix.py` fails if this file is out of date,
if a route has no login check, or if a staff route does not name its roles. Backend checks are the real protection; the screens only hide menus.

56 routes. Routes marked public: 4.

| Method | Path | Who can call it | Extra rule checked inside | Writes audit log |
|---|---|---|---|---|
| GET | `/api/admin/audit` | Logged in + staff: admin |  |  |
| GET | `/api/admin/cancellations` | Logged in + staff: complaint_officer, admin |  |  |
| GET | `/api/admin/complaints` | Logged in + staff: complaint_officer, admin |  |  |
| POST | `/api/admin/complaints/<uuid:complaint_id>/decide` | Logged in + staff: complaint_officer, admin |  | yes |
| GET | `/api/admin/no-shows` | Logged in + staff: complaint_officer, admin |  |  |
| POST | `/api/admin/no-shows/<uuid:no_show_id>/decide` | Logged in + staff: complaint_officer, admin | Never an officer who is part of the report. | yes |
| GET | `/api/admin/no-shows/<uuid:no_show_id>/evidence` | Logged in + staff: complaint_officer, admin | Every view is audited. | yes |
| POST | `/api/admin/payments/<uuid:attempt_id>/refunded` | Logged in + staff: payment_reviewer, admin |  | yes |
| GET | `/api/admin/payments/needs-refund` | Logged in + staff: payment_reviewer, admin |  |  |
| GET | `/api/admin/reports/summary` | Logged in + staff: admin |  |  |
| GET | `/api/admin/users` | Logged in + staff: admin |  |  |
| POST | `/api/admin/users/<uuid:user_id>/reactivate` | Logged in + staff: admin |  | yes |
| POST | `/api/admin/users/<uuid:user_id>/role` | Logged in + staff: admin | Not your own account. | yes |
| POST | `/api/admin/users/<uuid:user_id>/suspend` | Logged in + staff: admin | Not your own account. | yes |
| POST | `/api/auth/login` | Anyone (public) |  |  |
| GET | `/api/auth/me` | Logged in |  |  |
| POST | `/api/auth/otp/send` | Logged in |  |  |
| POST | `/api/auth/otp/verify` | Logged in |  |  |
| POST | `/api/auth/register` | Anyone (public) |  | yes |
| POST | `/api/auth/verify-email` | Anyone (public) |  |  |
| POST | `/api/bookings` | Logged in + email and phone verified + identity verified + student accounts only |  | yes |
| GET | `/api/bookings/<uuid:booking_id>` | Logged in | Only the student or the provider of that booking (403 for anyone else). |  |
| PATCH | `/api/bookings/<uuid:booking_id>/cancel` | Logged in | Only the student or the provider of that booking. | yes |
| GET | `/api/bookings/mine` | Logged in | Only bookings where I am the student or the provider. |  |
| POST | `/api/bookings/preview` | Logged in + email and phone verified + identity verified + student accounts only |  |  |
| POST | `/api/complaints` | Logged in + email and phone verified |  | yes |
| GET | `/api/complaints/mine` | Logged in | Only my own complaints. |  |
| POST | `/api/no-shows` | Logged in + email and phone verified |  | yes |
| POST | `/api/no-shows/<uuid:no_show_id>/appeal` | Logged in + email and phone verified | Only the person who was reported, once, within 7 days. | yes |
| POST | `/api/no-shows/<uuid:no_show_id>/respond` | Logged in + email and phone verified | Only the person who was reported. | yes |
| GET | `/api/no-shows/mine` | Logged in | Only reports I made or that are about me. |  |
| GET | `/api/notifications` | Logged in | Only my own notifications. |  |
| POST | `/api/notifications/read` | Logged in | Only my own notifications. |  |
| POST | `/api/offers` | Logged in + email and phone verified + identity verified + approved rider |  | yes |
| PATCH | `/api/offers/<uuid:offer_id>/cancel` | Logged in | Only the owner of the offer. | yes |
| GET | `/api/offers/mine` | Logged in | Only my own offers. |  |
| PATCH | `/api/offers/service` | Logged in + email and phone verified + identity verified + approved rider |  | yes |
| GET | `/api/payments/bkash/callback` | Anyone (public) | No login: bKash sends the browser here. The server asks bKash itself before trusting anything. |  |
| POST | `/api/payments/bkash/create` | Logged in + email and phone verified + identity verified + student accounts only |  | yes |
| GET | `/api/payments/mine` | Logged in | Only my own payments. |  |
| POST | `/api/payments/reconcile` | Logged in + staff: payment_reviewer, admin |  |  |
| GET | `/api/payments/status` | Logged in | Only the student who owns the booking. |  |
| POST | `/api/rides/provider-location` | Logged in + email and phone verified + identity verified + approved rider |  |  |
| POST | `/api/rides/search` | Logged in + email and phone verified + identity verified + student accounts only |  |  |
| GET | `/api/trips/<uuid:trip_id>` | Logged in | Only the two people of the booking (404 for anyone else). |  |
| POST | `/api/trips/<uuid:trip_id>/end` | Logged in + email and phone verified | Only the two people of the booking. | yes |
| POST | `/api/trips/<uuid:trip_id>/location` | Logged in + email and phone verified | Only the two people of the booking, only while the trip is in progress. |  |
| GET | `/api/trips/mine` | Logged in | Only my own trips. |  |
| POST | `/api/trips/start` | Logged in + email and phone verified |  | yes |
| POST | `/api/verification/documents` | Logged in + email and phone verified |  | yes |
| POST | `/api/verification/documents/<uuid:doc_id>/claim` | Logged in + staff: verification_officer, admin | Never your own documents. | yes |
| GET | `/api/verification/documents/<uuid:doc_id>/file` | Logged in | Owner, the assigned officer, or an admin. Every view is audited. | yes |
| POST | `/api/verification/documents/<uuid:doc_id>/review` | Logged in + staff: verification_officer, admin | Only the officer it is assigned to (or an admin). Never your own documents. | yes |
| GET | `/api/verification/queue` | Logged in + staff: verification_officer, admin |  |  |
| GET | `/api/verification/status` | Logged in |  |  |
| PUT | `/api/verification/vehicle` | Logged in + email and phone verified |  | yes |
