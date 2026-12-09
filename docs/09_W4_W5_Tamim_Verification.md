# Weeks 4-5 - Tamim: Verification Engine and Rider & Vehicle Approval
Covers FR-003..FR-010, FR-007, SEC-003/004, UC-002, UC-004, UC-005, AT-03, AT-04.

## How it works (simple)
1. A user uploads documents. **Upload never approves anything** (FR-008): every document starts as `pending`.
2. A verification officer **claims** a document, opens it, and **approves or rejects** it (a reason is required when rejecting).
3. After every decision, `verification_db.recompute()` sets the two columns the rest of the system already reads:
   - `users.identity_status`: `verified` only when ALL required documents are verified AND the institutional/official email was confirmed by link (a student ID alone is never enough, FR-004).
   - `rider_profiles.rider_status`: `verified` only when licence + motorcycle registration (+ vehicle document if uploaded) are verified AND a vehicle is on file. Not verified means Service goes OFF (FR-014).
4. Search, offers and bookings (Ali) already check those two columns, so an unapproved user is blocked with no extra code (AT-03). A missing student email blocks approval (AT-04).
5. Expiry (FR-010): licence and registration need an expiry date. When it passes, the document becomes `reverification_required` and provider functions switch off until re-verified.

## Required documents
| Account | Identity documents (officer-reviewed) | Plus |
|---|---|---|
| Student | `nid`, `student_id`, `enrolment` | institutional email confirmed by the verify-email link |
| Professional | `nid`, `employer_id`, `status_evidence` | official email confirmed by link |
| Any provider | `licence`, `bike_reg` (expiry date required), optional `vehicle_doc` | a vehicle (`PUT /vehicle`) |

## Endpoints (`/api/verification`)
| Method | Path | Who | Notes |
|---|---|---|---|
| GET | `/status` | logged in | identity status, rider status, documents (newest per type), what is still to upload |
| POST | `/documents` | contact-verified user | multipart form: `doc_type`, `file`, `expires_on` (YYYY-MM-DD). PDF, JPEG or PNG, max 5 MB, type checked from the file bytes |
| PUT | `/vehicle` | contact-verified user | JSON `{reg_no, model}`. One motorcycle per user; locked after approval |
| GET | `/queue` | verification_officer, admin | pending documents (never your own) |
| POST | `/documents/<id>/claim` | officer, admin | an officer reviews only documents assigned to them |
| GET | `/documents/<id>/file` | owner, assigned officer, admin | every access is written to the audit log |
| POST | `/documents/<id>/review` | assigned officer, admin | JSON `{decision: "verified"|"rejected", reason}` |

Users get a notification (in-app + email) for approved, rejected and expired.

## Set up an officer for testing
Register a normal account, then in the database: `UPDATE users SET staff_role='verification_officer' WHERE email='officer@yourdomain';`
(The admin screen for assigning roles is Sarwar's Week 7.)

## Files
`app/routes/verification.py`, `app/services/verification_rules.py` (pure rules), `verification_db.py`, `file_store.py`, `app/jobs/expire_verifications.py` (run daily), `db/migrations/006_tamim_verification.sql`, `tests/test_verification_rules.py` (21 tests, no database needed), `requests_verification.http`.

## Depends on
Sarwar's `notifier.py` (notifications), `app/jobs/__init__.py`, and his edits to `config.py` (8 MB upload limit) and `errors.py`.

## Limits (honest)
- Files are stored in `instance/private_docs` (add `instance/` to `.gitignore`). **Not done:** encryption at rest and a malware scanner (planned for Sarwar's Week 8).
- Real email sending for notifications needs SMTP settings (Sarwar).
- Not run against a real database in my environment: run `requests_verification.http` once.
