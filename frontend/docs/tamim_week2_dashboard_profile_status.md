# Frontend Week 2 - Tamim (T5, T6, T7)
| Screen | Path | Folder | Backend it uses |
|---|---|---|---|
| Dashboard (T5) | `/dashboard` | `src/features/dashboard` | `/api/auth/me`; `/api/bookings/mine` and `/api/offers/mine` (each card loads on its own and shows "not available yet" if its endpoint is missing) |
| Profile (T6) | `/profile` | `src/features/profile` | `/api/auth/me` to show; `PATCH /api/profile` to edit (NOT built, so the screen says "not available yet") |
| Verification status (T7) | `/verification` | `src/features/verification` | `/api/auth/me` (`identityStatus`) |

## Behaviour
- Logged-in users who open `/` are sent to `/dashboard` (Sarwar's Home does the redirect).
- Dashboard: progress bar (email, phone, identity), next-step link, quick actions (links depend on account type), my bookings, my offers, placeholder for trips/notifications/complaints.
- Verification status: shows all 5 statuses (FR-009) with plain-language text, the documents to prepare for students or professionals (FR-003, FR-005) and for providers (FR-007). The upload button is disabled until Week 3.

## Files
`dashboard/progress.js`, `DashboardPage.jsx`, `routes.jsx`; `profile/profileApi.js`, `ProfilePage.jsx`, `routes.jsx`; `verification/statusInfo.js`, `VerificationStatusPage.jsx`, `routes.jsx`; `auth/routes.jsx` now also collects the three route lists. Tests: `progress.test.js` (4), `statusInfo.test.js` (3).

## Backend gaps found
1. Profile update endpoint (`PATCH /api/profile`).
2. `/api/auth/me` does not return provider approval status or Service ON/OFF, so the dashboard cannot show them yet.

## Next (Week 3)
Student, professional and rider/vehicle document upload (T8 to T10), Verification Officer console (T11).
