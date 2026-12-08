"""Administration (FR-052, FR-053, UC-016..UC-018). Owner: Sarwar (Week 7). Every state-changing action writes the audit log
(actor, action, record, time, reason). Each person gets ONLY the actions of their role (SRS section 4):
  admin: roles, suspend/reactivate, reports, audit    complaint_officer (+admin): complaints, no-shows, cancellations
  payment_reviewer (+admin): refunds               verification_officer: see app/routes/verification.py"""
from typing import Literal, Optional
from uuid import UUID
from flask import Blueprint, jsonify, request, g, send_file
from pydantic import BaseModel, Field
from ..db import audit, fetch_all, tx
from ..errors import HttpError
from ..security import require_auth, require_staff
from ..services import case_service as cases, file_store, notifier

bp = Blueprint("admin", __name__)
ADMIN, CASE_STAFF, PAY_STAFF = ("admin",), ("complaint_officer", "admin"), ("payment_reviewer", "admin")
ROLES = ("none", "verification_officer", "complaint_officer", "payment_reviewer", "admin")
_STATUS = {"NOT_FOUND": 404, "FORBIDDEN": 403, "BAD_REQUEST": 400}
_iso = lambda d: d.isoformat() if d else None
_like = lambda s: "%" + s.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"

def _fail(e):
    return HttpError(_STATUS.get(e.code, 409), e.message, e.code)

# ---------------- people: roles, suspension ----------------
class RoleIn(BaseModel):
    staff_role: Literal["none", "verification_officer", "complaint_officer", "payment_reviewer", "admin"]

class SuspendIn(BaseModel):
    days: int = Field(default=60, ge=1, le=365)
    reason: str = Field(min_length=3, max_length=300)

@bp.get("/users")
@require_auth
@require_staff(*ADMIN)
def find_users():
    q = (request.args.get("email") or "").strip().lower()
    if len(q) < 2:
        raise HttpError(400, "Type at least 2 letters of the email")
    rows = fetch_all("""SELECT id, full_name, email, category, staff_role, identity_status, suspended_until FROM users
                         WHERE lower(email) LIKE %s ORDER BY email LIMIT 20""", (_like(q),))
    return jsonify([{"id": str(r["id"]), "fullName": r["full_name"], "email": r["email"], "category": r["category"], "staffRole": r["staff_role"],
                     "identityStatus": r["identity_status"], "suspendedUntil": _iso(r["suspended_until"])} for r in rows])

@bp.post("/users/<uuid:user_id>/role")
@require_auth
@require_staff(*ADMIN)
def set_role(user_id):
    d = RoleIn.model_validate(request.get_json(silent=True) or {})
    if str(user_id) == str(g.user["id"]):
        raise HttpError(400, "You cannot change your own role")
    with tx() as cur:
        cur.execute("UPDATE users SET staff_role = %s WHERE id = %s RETURNING id", (d.staff_role, str(user_id)))
        if not cur.fetchone():
            raise HttpError(404, "User not found")
        audit(cur, g.user["id"], "admin.set_role", "user", user_id, d.staff_role)
    return jsonify(ok=True, staffRole=d.staff_role)

@bp.post("/users/<uuid:user_id>/suspend")
@require_auth
@require_staff(*ADMIN)
def suspend(user_id):
    d = SuspendIn.model_validate(request.get_json(silent=True) or {})
    if str(user_id) == str(g.user["id"]):
        raise HttpError(400, "You cannot suspend yourself")
    with tx() as cur:
        cur.execute("""UPDATE users SET suspended_until = now() + make_interval(days => %s), suspension_reason = 'admin'
                        WHERE id = %s RETURNING suspended_until""", (d.days, str(user_id)))
        r = cur.fetchone()
        if not r:
            raise HttpError(404, "User not found")
        audit(cur, g.user["id"], "admin.suspend", "user", user_id, d.reason)
        notifier.notify(cur, user_id, "account.suspended", until=r["suspended_until"].date().isoformat(), reason=d.reason)
    return jsonify(ok=True, suspendedUntil=_iso(r["suspended_until"]))

@bp.post("/users/<uuid:user_id>/reactivate")
@require_auth
@require_staff(*ADMIN)
def reactivate(user_id):
    with tx() as cur:
        cur.execute("""UPDATE users SET suspended_until = NULL, suspension_reason = NULL
                        WHERE id = %s AND suspended_until IS NOT NULL RETURNING id""", (str(user_id),))
        if not cur.fetchone():
            raise HttpError(409, "This account is not suspended", "NOT_SUSPENDED")
        audit(cur, g.user["id"], "admin.reactivate", "user", user_id)
        notifier.notify(cur, user_id, "account.reactivated")
    return jsonify(ok=True)

# ---------------- complaints ----------------
class DecideComplaintIn(BaseModel):
    status: Literal["resolved", "dismissed"]
    outcome: str = Field(min_length=3, max_length=500)

@bp.get("/complaints")
@require_auth
@require_staff(*CASE_STAFF)
def list_complaints():
    status = request.args.get("status", "open")
    if status not in ("open", "resolved", "dismissed", "all"):
        raise HttpError(400, "status must be open, resolved, dismissed or all")
    rows = fetch_all("""SELECT c.id, c.booking_id, c.kind, c.details, c.status, c.outcome, c.created_at, u.full_name AS reporter
                          FROM complaints c LEFT JOIN users u ON u.id = c.reporter_id
                         WHERE (%s = 'all' OR c.status = %s) ORDER BY c.created_at LIMIT 100""", (status, status))
    return jsonify([{"id": str(r["id"]), "bookingId": str(r["booking_id"]) if r["booking_id"] else None, "kind": r["kind"], "details": r["details"],
                     "status": r["status"], "outcome": r["outcome"], "createdAt": _iso(r["created_at"]), "reporter": r["reporter"]} for r in rows])

@bp.post("/complaints/<uuid:complaint_id>/decide")
@require_auth
@require_staff(*CASE_STAFF)
def decide_complaint(complaint_id):
    d = DecideComplaintIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            res = cases.decide_complaint(cur, complaint_id, g.user["id"], d.status, d.outcome)
            audit(cur, g.user["id"], f"complaint.{d.status}", "complaint", complaint_id, d.outcome)
    except cases.CaseError as e:
        raise _fail(e)
    return jsonify(res)

# ---------------- no-shows ----------------
class DecideNoShowIn(BaseModel):
    decision: Literal["confirmed", "dismissed"]
    note: str = Field(min_length=3, max_length=500)

@bp.get("/no-shows")
@require_auth
@require_staff(*CASE_STAFF)
def list_no_shows():
    """scope=review (default): ready for a decision (responded, appealed, or no response after 48 h). scope=all: latest 100."""
    scope = request.args.get("scope", "review")
    if scope not in ("review", "all"):
        raise HttpError(400, "scope must be review or all")
    rows = fetch_all("""SELECT n.id, n.booking_id, n.status, n.details, n.response, n.appeal_text, n.evidence_key IS NOT NULL AS has_evidence,
                               n.created_at, n.decided_at, n.decision_note, rp.full_name AS reporter, ac.full_name AS accused,
                               o.origin_name, o.destination_name
                          FROM no_shows n JOIN bookings b ON b.id = n.booking_id JOIN ride_offers o ON o.id = b.offer_id
                          LEFT JOIN users rp ON rp.id = n.reporter_id LEFT JOIN users ac ON ac.id = n.accused_id
                         WHERE (%s = 'all' OR n.status IN ('responded','appealed') OR (n.status = 'reported' AND n.created_at <= now() - interval '48 hours'))
                         ORDER BY n.created_at LIMIT 100""", (scope,))
    return jsonify([{"id": str(r["id"]), "bookingId": str(r["booking_id"]), "status": r["status"], "trip": f"{r['origin_name']} to {r['destination_name']}",
                     "details": r["details"], "response": r["response"], "appeal": r["appeal_text"], "hasEvidence": r["has_evidence"],
                     "reporter": r["reporter"], "accused": r["accused"], "createdAt": _iso(r["created_at"]),
                     "decidedAt": _iso(r["decided_at"]), "decision": r["decision_note"]} for r in rows])

@bp.get("/no-shows/<uuid:no_show_id>/evidence")
@require_auth
@require_staff(*CASE_STAFF)
def evidence(no_show_id):
    """Every view of evidence is written to the audit log (SEC-003)."""
    with tx() as cur:
        cur.execute("SELECT evidence_key, evidence_mime FROM no_shows WHERE id = %s", (str(no_show_id),))
        r = cur.fetchone()
        if not r or not r["evidence_key"]:
            raise HttpError(404, "No evidence file")
        audit(cur, g.user["id"], "noshow.evidence_view", "no_show", no_show_id)
    resp = send_file(file_store.path_for(r["evidence_key"]), mimetype=r["evidence_mime"], as_attachment=False, max_age=0)
    resp.headers["Cache-Control"] = "private, no-store"
    return resp

@bp.post("/no-shows/<uuid:no_show_id>/decide")
@require_auth
@require_staff(*CASE_STAFF)
def decide_no_show(no_show_id):
    """First decision, or the final decision on an appeal. Three counted confirmations suspend the person for two months (FR-049)."""
    d = DecideNoShowIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            res = cases.decide_no_show(cur, no_show_id, g.user["id"], d.decision, d.note)
            audit(cur, g.user["id"], f"noshow.{d.decision}", "no_show", no_show_id, d.note)
    except cases.CaseError as e:
        raise _fail(e)
    return jsonify(res)

# ---------------- cancellations (read only) ----------------
@bp.get("/cancellations")
@require_auth
@require_staff(*CASE_STAFF)
def cancellations():
    rows = fetch_all("""SELECT b.id, b.cancelled_at, b.cancel_reason, b.cancelled_by, b.student_id, o.provider_id, o.origin_name, o.destination_name, o.departure_at
                          FROM bookings b JOIN ride_offers o ON o.id = b.offer_id WHERE b.state = 'cancelled'
                         ORDER BY b.cancelled_at DESC NULLS LAST LIMIT 100""")
    who = lambda r: "system" if r["cancelled_by"] is None else "student" if str(r["cancelled_by"]) == str(r["student_id"]) else "provider"
    return jsonify([{"id": str(r["id"]), "cancelledAt": _iso(r["cancelled_at"]), "cancelledBy": who(r), "reason": r["cancel_reason"],
                     "trip": f"{r['origin_name']} to {r['destination_name']}", "departureAt": _iso(r["departure_at"])} for r in rows])

# ---------------- payments that need a refund ----------------
class RefundIn(BaseModel):
    reference: str = Field(min_length=3, max_length=100)

@bp.get("/payments/needs-refund")
@require_auth
@require_staff(*PAY_STAFF)
def needs_refund():
    rows = fetch_all("""SELECT pa.id, pa.booking_id, pa.amount_bdt, pa.state, pa.gateway_trx_id, pa.created_at, o.origin_name, o.destination_name, u.full_name, u.email
                          FROM payment_attempts pa JOIN bookings b ON b.id = pa.booking_id JOIN ride_offers o ON o.id = b.offer_id
                          JOIN users u ON u.id = b.student_id WHERE pa.needs_refund ORDER BY pa.created_at LIMIT 100""")
    return jsonify([{"id": str(r["id"]), "bookingId": str(r["booking_id"]), "amountBdt": str(r["amount_bdt"]), "state": r["state"], "bkashTrxId": r["gateway_trx_id"],
                     "createdAt": _iso(r["created_at"]), "trip": f"{r['origin_name']} to {r['destination_name']}", "student": r["full_name"], "email": r["email"]} for r in rows])

@bp.post("/payments/<uuid:attempt_id>/refunded")
@require_auth
@require_staff(*PAY_STAFF)
def mark_refunded(attempt_id):
    """Record that the money was returned (for example through the bKash merchant panel). The refund policy is still open (OR-03)."""
    d = RefundIn.model_validate(request.get_json(silent=True) or {})
    with tx() as cur:
        cur.execute("""UPDATE payment_attempts pa SET state = 'refunded', needs_refund = false, refund_ref = %s
                        WHERE pa.id = %s AND pa.needs_refund RETURNING pa.booking_id, pa.amount_bdt""", (d.reference.strip(), str(attempt_id)))
        r = cur.fetchone()
        if not r:
            raise HttpError(409, "This payment does not need a refund", "NO_REFUND_NEEDED")
        cur.execute("""SELECT b.student_id, o.origin_name, o.destination_name FROM bookings b JOIN ride_offers o ON o.id = b.offer_id WHERE b.id = %s""", (str(r["booking_id"]),))
        b = cur.fetchone()
        audit(cur, g.user["id"], "payment.refunded", "payment_attempt", attempt_id, d.reference.strip())
        notifier.notify(cur, b["student_id"], "payment.refunded", amount=r["amount_bdt"], origin=b["origin_name"], destination=b["destination_name"])
    return jsonify(ok=True)

# ---------------- reports and audit ----------------
@bp.get("/reports/summary")
@require_auth
@require_staff(*ADMIN)
def summary():
    def one(cur, sql):
        cur.execute(sql); return cur.fetchone()
    def groups(cur, table, col):
        cur.execute(f"SELECT {col} AS k, count(*) AS n FROM {table} GROUP BY {col}"); return {r["k"]: r["n"] for r in cur.fetchall()}
    with tx() as cur:
        u = one(cur, """SELECT count(*) AS total, count(*) FILTER (WHERE category = 'student') AS students,
                               count(*) FILTER (WHERE category = 'professional') AS professionals,
                               count(*) FILTER (WHERE identity_status = 'verified') AS identity_verified,
                               count(*) FILTER (WHERE suspended_until > now()) AS suspended FROM users""")
        p = one(cur, """SELECT count(*) FILTER (WHERE state = 'confirmed') AS confirmed, COALESCE(sum(amount_bdt) FILTER (WHERE state = 'confirmed'), 0) AS confirmed_bdt,
                               count(*) FILTER (WHERE needs_refund) AS needs_refund FROM payment_attempts""")
        out = {"users": {"total": u["total"], "students": u["students"], "professionals": u["professionals"], "identityVerified": u["identity_verified"], "suspended": u["suspended"]},
               "offersPublished": one(cur, "SELECT count(*) AS n FROM ride_offers WHERE state = 'published'")["n"],
               "bookings": groups(cur, "bookings", "state"), "trips": groups(cur, "trips", "state"),
               "complaints": groups(cur, "complaints", "status"), "noShows": groups(cur, "no_shows", "status"),
               "payments": {"confirmedCount": p["confirmed"], "confirmedTotalBdt": str(p["confirmed_bdt"]), "needsRefund": p["needs_refund"]}}
    return jsonify(out)

@bp.get("/audit")
@require_auth
@require_staff(*ADMIN)
def audit_log():
    """Newest first. ?limit=50 (max 200)  ?before=<id> for the next page  ?action=booking. (prefix filter)."""
    try:
        limit = max(1, min(int(request.args.get("limit", 50)), 200))
        before = int(request.args["before"]) if request.args.get("before") else None
    except ValueError:
        raise HttpError(400, "limit and before must be numbers")
    action = (request.args.get("action") or "").strip()
    rows = fetch_all("""SELECT a.id, a.actor_id, u.full_name AS actor, a.action, a.record_type, a.record_id, a.reason, a.created_at
                          FROM audit_log a LEFT JOIN users u ON u.id = a.actor_id
                         WHERE (%s::bigint IS NULL OR a.id < %s::bigint) AND (%s = '' OR a.action LIKE %s)
                         ORDER BY a.id DESC LIMIT %s""", (before, before, action, _like(action)[:-1] + "%" if action else "", limit))
    return jsonify([{"id": r["id"], "actorId": str(r["actor_id"]) if r["actor_id"] else None, "actor": r["actor"], "action": r["action"], "recordType": r["record_type"],
                     "recordId": r["record_id"], "reason": r["reason"], "at": _iso(r["created_at"])} for r in rows])
