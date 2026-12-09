"""Verification decisions (FR-003..FR-010). Owner: Tamim (Weeks 4-5). Pure functions: no Flask, no database."""
from datetime import date

IDENTITY_DOCS = {                                   # evidence reviewed by an officer, per account type
    "student": ["nid", "student_id", "enrolment"],                    # FR-003 (+ institutional email by link)
    "professional": ["nid", "employer_id", "status_evidence"],        # FR-005 (+ official email by link)
}
RIDER_DOCS = ["licence", "bike_reg"]                # FR-007; "vehicle_doc" is an optional extra
RIDER_DOC_TYPES = {"licence", "bike_reg", "vehicle_doc"}
NEEDS_EXPIRY = {"licence", "bike_reg"}              # FR-010: expiry disables provider functions until re-verified
LABELS = {"nid": "National ID", "student_id": "Student ID card", "enrolment": "Current enrolment proof",
          "employer_id": "Employer ID or appointment letter", "status_evidence": "Employment status evidence",
          "licence": "Motorcycle driving licence", "bike_reg": "Motorcycle registration", "vehicle_doc": "Other vehicle document"}

def latest_by_type(docs):
    """Newest document of each type. Re-uploading replaces the old one in the decision."""
    best = {}
    for d in docs:
        k = d["doc_type"]
        if k not in best or (d["uploaded_at"], str(d["id"])) > (best[k]["uploaded_at"], str(best[k]["id"])):
            best[k] = d
    return best

def effective_state(doc, today):
    """A verified document whose expiry date has passed counts as 'reverification_required'."""
    if doc["status"] == "verified" and doc.get("expires_on") and doc["expires_on"] < today:
        return "reverification_required"
    return doc["status"]

def _combine(states, missing, extra_ok=True):
    if "rejected" in states: return "rejected"
    if "reverification_required" in states: return "reverification_required"
    if missing or "pending" in states or not extra_ok: return "pending"
    return "verified"

def identity_status(category, docs, email_ok, today, current=None):
    """All required documents verified AND the institutional/official email confirmed -> 'verified'.
    A student ID alone is never enough (FR-004). 'suspended' is set by an administrator and never overwritten here."""
    if current == "suspended":
        return "suspended"
    required = IDENTITY_DOCS.get(category)
    if not required:
        return current or "pending"
    latest = latest_by_type(docs)
    states = [effective_state(latest[t], today) for t in required if t in latest]
    missing = any(t not in latest for t in required)
    return _combine(states, missing, extra_ok=bool(email_ok))

def rider_status(docs, has_vehicle, today):
    """Licence + motorcycle registration (+ vehicle document if one was uploaded) verified, and a vehicle on file."""
    latest = latest_by_type(docs)
    required = list(RIDER_DOCS) + (["vehicle_doc"] if "vehicle_doc" in latest else [])
    states = [effective_state(latest[t], today) for t in required if t in latest]
    missing = any(t not in latest for t in required)
    return _combine(states, missing, extra_ok=bool(has_vehicle))

def to_upload(required, latest, today):
    """Document types the user still has to (re)submit: never uploaded, rejected, or expired."""
    return [t for t in required if t not in latest or effective_state(latest[t], today) in ("rejected", "reverification_required")]

def validate_upload(doc_type, category, expires_on, today):
    """Returns (error_message_or_None, expiry_date_or_None)."""
    allowed = set(IDENTITY_DOCS.get(category, [])) | RIDER_DOC_TYPES
    if doc_type not in allowed:
        return "This document type is not allowed for your account type.", None
    exp = None
    if expires_on:
        try:
            exp = date.fromisoformat(str(expires_on))
        except ValueError:
            return "Expiry date must look like 2027-12-31.", None
        if exp <= today:
            return "This document has already expired.", None
    if doc_type in NEEDS_EXPIRY and exp is None:
        return f"{LABELS[doc_type]} needs an expiry date.", None
    return None, exp
