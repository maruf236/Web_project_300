"""Identity verification and rider/vehicle approval (UC-002, UC-004, UC-005). Owner: Tamim (Weeks 4-5).
Upload never approves anything (FR-008): an assigned officer reviews every document."""
import os
from datetime import date
from typing import Literal, Optional
from uuid import UUID
from flask import Blueprint, request, jsonify, g, send_file
from pydantic import BaseModel, Field
from .. import limiter
from ..db import tx, audit
from ..errors import HttpError
from ..security import require_auth, require_contact_verified, require_staff
from ..services import file_store, notifier, verification_db as vdb, verification_rules as rules

bp = Blueprint("verification", __name__)
OFFICERS = ("verification_officer", "admin")
_WHAT = {"identity": "identity documents", "rider": "rider and vehicle documents"}
_EVENT = {"verified": "verification.verified", "rejected": "verification.rejected", "reverification_required": "verification.reverification_required"}

def _notify_changes(cur, user_id, changes, reason=""):
    for kind, (_old, new) in changes.items():
        if new in _EVENT:
            notifier.notify(cur, user_id, _EVENT[new], what=_WHAT[kind], reason=reason or "see your verification page")

def _doc(d):
    return {"id": str(d["id"]), "docType": d["doc_type"], "label": rules.LABELS.get(d["doc_type"], d["doc_type"]),
            "status": rules.effective_state(d, date.today()), "rejectReason": d.get("reject_reason"),
            "expiresOn": d["expires_on"].isoformat() if d.get("expires_on") else None, "uploadedAt": d["uploaded_at"].isoformat()}

@bp.get("/status")
@require_auth
def status():
    uid, today = g.user["id"], date.today()
    with tx() as cur:
        _notify_changes(cur, uid, vdb.expire_overdue(cur, uid))
        cur.execute("SELECT category, identity_status FROM users WHERE id=%s", (str(uid),)); u = cur.fetchone()
        cur.execute("""SELECT id, doc_type, status, reject_reason, expires_on, uploaded_at FROM verification_documents
                        WHERE user_id=%s""", (str(uid),)); docs = cur.fetchall()
        cur.execute("SELECT id, reg_no, model, registration_expiry FROM vehicles WHERE owner_id=%s", (str(uid),)); v = cur.fetchone()
        cur.execute("SELECT rider_status, licence_expiry FROM rider_profiles WHERE user_id=%s", (str(uid),)); rp = cur.fetchone()
        table, col = ("student_profiles", "institution_email_verified_at") if u["category"] == "student" else ("professional_profiles", "official_email_verified_at")
        cur.execute(f"SELECT {col} IS NOT NULL AS ok FROM {table} WHERE user_id=%s", (str(uid),)); em = cur.fetchone()
    latest = rules.latest_by_type(docs)
    required = rules.IDENTITY_DOCS[u["category"]]
    return jsonify(
        category=u["category"], identityStatus=u["identity_status"], workEmailChecked=bool(em and em["ok"]),
        identity={"required": required, "toUpload": rules.to_upload(required, latest, today)},
        rider={"status": rp["rider_status"] if rp else "not_started", "required": rules.RIDER_DOCS,
               "toUpload": rules.to_upload(rules.RIDER_DOCS, latest, today), "hasVehicle": v is not None,
               "vehicle": {"regNo": v["reg_no"], "model": v["model"]} if v else None},
        documents=sorted((_doc(d) for d in latest.values()), key=lambda x: x["docType"]))

@bp.post("/documents")
@require_auth
@require_contact_verified
@limiter.limit("30 per hour")
def upload():
    doc_type = (request.form.get("doc_type") or "").strip()
    err, expires = rules.validate_upload(doc_type, g.user["category"], request.form.get("expires_on"), date.today())
    if err:
        raise HttpError(400, err)
    f = request.files.get("file")
    if not f:
        raise HttpError(400, "Choose a file to upload")
    data = f.read(file_store.MAX_BYTES + 1)
    if not data:
        raise HttpError(400, "The file is empty")
    if len(data) > file_store.MAX_BYTES:
        raise HttpError(413, f"The file is larger than {file_store.MAX_BYTES // (1024 * 1024)} MB")
    kind = file_store.sniff(data)
    if not kind:
        raise HttpError(400, "Only PDF, JPEG or PNG files are accepted")
    key = file_store.save(data, kind[0])
    try:
        with tx() as cur:
            cur.execute("""INSERT INTO verification_documents(user_id, doc_type, storage_key, expires_on, mime, size_bytes, original_name)
                           VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id, doc_type, status, reject_reason, expires_on, uploaded_at""",
                        (str(g.user["id"]), doc_type, key, expires, kind[1], len(data), os.path.basename(f.filename or "")[:100] or None))
            row = cur.fetchone()
            audit(cur, g.user["id"], "verification.upload", "verification_document", row["id"])
            _notify_changes(cur, g.user["id"], vdb.recompute(cur, g.user["id"]))
    except Exception:
        file_store.delete(key)            # do not leave an orphan file if the database step failed
        raise
    return jsonify(_doc(row)), 201

class VehicleIn(BaseModel):
    reg_no: str = Field(min_length=4, max_length=20, pattern=r"^[A-Za-z0-9 \-]+$")
    model: Optional[str] = Field(default=None, max_length=60)

@bp.put("/vehicle")
@require_auth
@require_contact_verified
def vehicle():
    """One motorcycle per provider. Once the rider is approved the registration number is locked."""
    d = VehicleIn.model_validate(request.get_json(silent=True) or {})
    reg = " ".join(d.reg_no.upper().split())
    uid = str(g.user["id"])
    with tx() as cur:
        cur.execute("SELECT id, reg_no FROM vehicles WHERE owner_id=%s FOR UPDATE", (uid,)); v = cur.fetchone()
        if v:
            cur.execute("SELECT rider_status FROM rider_profiles WHERE user_id=%s", (uid,)); rp = cur.fetchone()
            if rp and rp["rider_status"] == "verified" and v["reg_no"] != reg:
                raise HttpError(409, "Your approved motorcycle cannot be changed here. Contact a verification officer.", "VEHICLE_LOCKED")
            cur.execute("UPDATE vehicles SET reg_no=%s, model=%s WHERE id=%s", (reg, d.model, v["id"]))
        else:
            cur.execute("INSERT INTO vehicles(owner_id, reg_no, model) VALUES(%s,%s,%s)", (uid, reg, d.model))
        audit(cur, g.user["id"], "vehicle.save", "user", uid)
        _notify_changes(cur, uid, vdb.recompute(cur, uid))
    return jsonify(vehicle={"regNo": reg, "model": d.model})

# ---------------- officer side ----------------
@bp.get("/queue")
@require_auth
@require_staff(*OFFICERS)
def queue():
    """Pending documents that are unclaimed or claimed by me. Never includes my own documents."""
    admin = g.user["staff_role"] == "admin"
    with tx() as cur:
        for uid, ch in vdb.expire_overdue(cur).items():
            _notify_changes(cur, uid, ch)
        cur.execute("""SELECT d.id, d.doc_type, d.uploaded_at, d.assigned_to, d.expires_on, u.full_name, u.category
                         FROM verification_documents d JOIN users u ON u.id = d.user_id
                        WHERE d.status='pending' AND d.user_id <> %s AND (d.assigned_to IS NULL OR d.assigned_to = %s OR %s)
                        ORDER BY d.uploaded_at LIMIT 100""", (str(g.user["id"]), str(g.user["id"]), admin))
        rows = cur.fetchall()
    return jsonify([{"id": str(r["id"]), "docType": r["doc_type"], "label": rules.LABELS.get(r["doc_type"], r["doc_type"]),
                     "applicant": r["full_name"], "category": r["category"], "uploadedAt": r["uploaded_at"].isoformat(),
                     "expiresOn": r["expires_on"].isoformat() if r["expires_on"] else None,
                     "claimedByMe": str(r["assigned_to"]) == str(g.user["id"])} for r in rows])

@bp.post("/documents/<uuid:doc_id>/claim")
@require_auth
@require_staff(*OFFICERS)
def claim(doc_id):
    with tx() as cur:
        cur.execute("SELECT user_id FROM verification_documents WHERE id=%s", (str(doc_id),)); d = cur.fetchone()
        if not d:
            raise HttpError(404, "Document not found")
        if str(d["user_id"]) == str(g.user["id"]):
            raise HttpError(403, "You cannot review your own documents")
        cur.execute("""UPDATE verification_documents SET assigned_to=%s, assigned_at=now()
                        WHERE id=%s AND status='pending' AND (assigned_to IS NULL OR assigned_to=%s) RETURNING id""",
                    (str(g.user["id"]), str(doc_id), str(g.user["id"])))
        if not cur.fetchone():
            raise HttpError(409, "This document is already assigned to someone else or is not pending", "NOT_CLAIMABLE")
        audit(cur, g.user["id"], "verification.claim", "verification_document", doc_id)
    return jsonify(ok=True)

@bp.get("/documents/<uuid:doc_id>/file")
@require_auth
def download(doc_id):
    """The owner, the assigned officer, or an administrator. Every access is written to the audit log (SEC-003)."""
    with tx() as cur:
        cur.execute("SELECT user_id, assigned_to, storage_key, mime, original_name FROM verification_documents WHERE id=%s", (str(doc_id),))
        d = cur.fetchone()
        me = str(g.user["id"])
        allowed = d and (str(d["user_id"]) == me or (g.user["staff_role"] == "admin") or
                         (g.user["staff_role"] == "verification_officer" and str(d["assigned_to"]) == me))
        if not allowed:
            raise HttpError(404, "Document not found")            # same answer whether it exists or not
        audit(cur, g.user["id"], "document.view", "verification_document", doc_id)
    resp = send_file(file_store.path_for(d["storage_key"]), mimetype=d["mime"], download_name=d["original_name"] or "document",
                     as_attachment=False, max_age=0)
    resp.headers["Cache-Control"] = "private, no-store"
    return resp

class ReviewIn(BaseModel):
    decision: Literal["verified", "rejected"]
    reason: Optional[str] = Field(default=None, max_length=500)

@bp.post("/documents/<uuid:doc_id>/review")
@require_auth
@require_staff(*OFFICERS)
def review(doc_id):
    d = ReviewIn.model_validate(request.get_json(silent=True) or {})
    reason = (d.reason or "").strip()
    if d.decision == "rejected" and len(reason) < 3:
        raise HttpError(400, "Give a reason when rejecting a document")
    me = str(g.user["id"])
    with tx() as cur:
        cur.execute("SELECT id, user_id, status, assigned_to FROM verification_documents WHERE id=%s FOR UPDATE", (str(doc_id),))
        doc = cur.fetchone()
        if not doc:
            raise HttpError(404, "Document not found")
        if str(doc["user_id"]) == me:
            raise HttpError(403, "You cannot review your own documents")
        if doc["status"] != "pending":
            raise HttpError(409, "This document was already reviewed", "ALREADY_REVIEWED")
        if g.user["staff_role"] != "admin" and str(doc["assigned_to"]) != me:
            raise HttpError(403, "Claim this document before reviewing it", "NOT_ASSIGNED")
        cur.execute("""UPDATE verification_documents SET status=%s, reviewer_id=%s, reviewed_at=now(), reject_reason=%s
                        WHERE id=%s""", (d.decision, me, reason if d.decision == "rejected" else None, str(doc_id)))
        audit(cur, g.user["id"], f"verification.{d.decision}", "verification_document", doc_id, reason or None)
        changes = vdb.recompute(cur, doc["user_id"])
        _notify_changes(cur, doc["user_id"], changes, reason)
    return jsonify(decision=d.decision, identityStatus=changes.get("identity", (None, None))[1], riderStatus=changes.get("rider", (None, None))[1])
