# Frontend Week 3 - Tamim (T8, T9, T10, T11)
All four screens use REAL backend endpoints (`/api/verification/*`, built in backend Weeks 4-5).

| Task | Screen | Path | Who | Backend it uses |
|---|---|---|---|---|
| T8, T9 | Identity documents (student or professional) | `/verification/upload` | verified email + phone | `GET /status`, `POST /documents` |
| T10 | Rider and vehicle setup (motorcycle, licence, registration) | `/rider` | verified email + phone | `GET /status`, `PUT /vehicle`, `POST /documents` |
| T11 | Officer console (queue, claim, preview, approve or reject) | `/officer` | `verification_officer`, `admin` | `GET /queue`, `POST /documents/<id>/claim`, `GET /documents/<id>/file`, `POST /documents/<id>/review` |

## How it follows the backend rules
- One data-driven page serves students and professionals: the backend's `identity.required` list says which documents each account type needs (FR-003, FR-005).
- Upload never approves (FR-008): every file shows "Pending review" until an officer decides. A rejected document shows the officer's reason and an upload box for a corrected file.
- Licence and registration need an expiry date in the future (FR-010); other documents may carry one. Files: PDF, JPEG or PNG, up to 5 MB (checked here and again by the backend).
- If the institutional or official email is not confirmed, a warning explains that identity cannot be approved (AT-04).
- The officer sees only documents that are unclaimed or claimed by them, never their own. To preview a file the screen downloads it with the login token (a plain link cannot send the token), and each open is written to the audit log by the backend.
- Rejecting needs a reason; the applicant sees it.

## Files
`verification/`: `docRules.js` (pure rules), `verificationApi.js`, `DocumentRow.jsx`, `UploadDocumentsPage.jsx`, `RiderPage.jsx`, `OfficerConsolePage.jsx`, `routes.jsx` (updated), `VerificationStatusPage.jsx` (upload button now works), `docRules.test.js` (7 tests). `dashboard/DashboardPage.jsx`: quick links to bookings, trips, rider setup and complaints.

## To test
Run the backend, register a student, confirm email and phone, open `/verification/upload`. Make an officer in the database: `UPDATE users SET staff_role='verification_officer' WHERE email='...'`, log in as that officer, open `/officer`.

## Not done / limits
- Never opened in a browser here; run it once.
- Notification centre is Week 4 (T12). Password recovery has no backend yet.
