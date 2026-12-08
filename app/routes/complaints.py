"""Complaints and no-show reports (UC-016, UC-017). Owner: Sarwar (Week 7). Matches docs/trips_complaints_api_contract.md
and the frontend screen frontend/src/features/complaints. Officers decide in app/routes/admin.py."""
from typing import Optional
from uuid import UUID
from flask import Blueprint, jsonify, request, g
from pydantic import BaseModel, Field, field_validator
from ..db import tx, audit
from ..errors import HttpError
from ..security import require_auth, require_contact_verified
from ..services import case_service as svc, file_store

complaints_bp = Blueprint("complaints", __name__)
noshows_bp = Blueprint("noshows", __name__)
_STATUS = {"NOT_FOUND": 404, "FORBIDDEN": 403, "BAD_REQUEST": 400}      # everything else is 409

def _fail(e):
    return HttpError(_STATUS.get(e.code, 409), e.message, e.code)

class ComplaintIn(BaseModel):
    booking_id: Optional[UUID] = None
    kind: str
    details: str = Field(min_length=1, max_length=1000)

    @field_validator("details")
    @classmethod
    def _enough(cls, v):
        if len(v.strip()) < 10:
            raise ValueError("Describe what happened (at least 10 characters).")
        return v.strip()

class TextIn(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def _enough(cls, v):
        if len(v.strip()) < 5:
            raise ValueError("Write at least 5 characters.")
        return v.strip()

@complaints_bp.get("/mine")
@require_auth
def my_complaints():
    with tx() as cur:
        return jsonify(svc.list_complaints(cur, g.user["id"]))

@complaints_bp.post("")
@require_auth
@require_contact_verified
def create_complaint():
    d = ComplaintIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            c = svc.create_complaint(cur, g.user["id"], d.booking_id, d.kind, d.details)
            audit(cur, g.user["id"], "complaint.create", "complaint", c["id"])
    except svc.CaseError as e:
        raise _fail(e)
    return jsonify(c), 201

@noshows_bp.get("/mine")
@require_auth
def my_no_shows():
    with tx() as cur:
        return jsonify(svc.list_no_shows(cur, g.user["id"]))

@noshows_bp.post("")
@require_auth
@require_contact_verified
def create_no_show():
    """multipart/form-data: booking_id, details, optional file (PDF, JPEG or PNG, 5 MB) as evidence."""
    try:
        booking_id = UUID(request.form.get("booking_id", ""))
    except ValueError:
        raise HttpError(400, "booking_id is required")
    details = (request.form.get("details") or "").strip()
    if not 10 <= len(details) <= 1000:
        raise HttpError(400, "Describe what happened (10 to 1000 characters).")
    key = mime = None
    f = request.files.get("file")
    if f and f.filename:
        data = f.read(file_store.MAX_BYTES + 1)
        if len(data) > file_store.MAX_BYTES:
            raise HttpError(413, "The evidence file is larger than 5 MB")
        kind = file_store.sniff(data)
        if not data or not kind:
            raise HttpError(400, "Evidence must be a PDF, JPEG or PNG file")
        key, mime = file_store.save(data, kind[0]), kind[1]
    try:
        with tx() as cur:
            nid = svc.create_no_show(cur, g.user["id"], booking_id, details, key, mime)
            audit(cur, g.user["id"], "noshow.report", "no_show", nid)
            cur.execute("""SELECT n.id, n.booking_id, n.status, n.details, n.created_at, n.reporter_id, n.accused_id, n.decided_at,
                                  n.appealed_at, n.decision_note FROM no_shows n WHERE n.id = %s""", (str(nid),))
            body = svc.no_show_json(cur.fetchone(), g.user["id"])
    except svc.CaseError as e:
        if key: file_store.delete(key)
        raise _fail(e)
    except Exception:
        if key: file_store.delete(key)
        raise
    return jsonify(body), 201

@noshows_bp.post("/<uuid:no_show_id>/respond")
@require_auth
@require_contact_verified
def respond(no_show_id):
    d = TextIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            svc.respond(cur, no_show_id, g.user["id"], d.text)
            audit(cur, g.user["id"], "noshow.respond", "no_show", no_show_id)
    except svc.CaseError as e:
        raise _fail(e)
    return jsonify(ok=True)

@noshows_bp.post("/<uuid:no_show_id>/appeal")
@require_auth
@require_contact_verified
def appeal(no_show_id):
    d = TextIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            svc.appeal(cur, no_show_id, g.user["id"], d.text)
            audit(cur, g.user["id"], "noshow.appeal", "no_show", no_show_id)
    except svc.CaseError as e:
        raise _fail(e)
    return jsonify(ok=True)
