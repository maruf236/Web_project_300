"""Complaints, no-shows and suspension (UC-015..UC-018). Owner: Sarwar (Week 7). Needs only a psycopg2 cursor.
Every decision is written to the audit log by the caller (FR-051, FR-053). An unreviewed accusation never suspends anyone (FR-048)."""
from datetime import datetime, timezone
from . import case_rules as cr, notifier

class CaseError(Exception):
    """code: NOT_FOUND | FORBIDDEN | BAD_REQUEST | NOT_ALLOWED | ALREADY_REPORTED | CANCELLED_BOOKING | NOT_CONFIRMED | TRIP_STARTED | TOO_EARLY"""
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message

_iso = lambda d: d.isoformat() if d else None
_now = lambda: datetime.now(timezone.utc)
_role = lambda uid, a, b: "student" if str(uid) == str(a) else "provider" if str(uid) == str(b) else None

# ---------------- complaints ----------------
def complaint_json(r):
    return {"id": str(r["id"]), "bookingId": str(r["booking_id"]) if r["booking_id"] else None, "kind": r["kind"], "details": r["details"],
            "status": r["status"], "createdAt": _iso(r["created_at"]), "outcome": r["outcome"]}

def create_complaint(cur, uid, booking_id, kind, details):
    if kind not in cr.COMPLAINT_KINDS: raise CaseError("BAD_REQUEST", "Unknown complaint type.")
    if booking_id:
        cur.execute("SELECT b.student_id, o.provider_id FROM bookings b JOIN ride_offers o ON o.id = b.offer_id WHERE b.id = %s", (str(booking_id),))
        b = cur.fetchone()
        if not b or _role(uid, b["student_id"], b["provider_id"]) is None: raise CaseError("NOT_FOUND", "Booking not found")
    cur.execute("""INSERT INTO complaints(reporter_id, booking_id, kind, details) VALUES(%s,%s,%s,%s)
                   RETURNING id, booking_id, kind, details, status, created_at, outcome""", (str(uid), str(booking_id) if booking_id else None, kind, details))
    return complaint_json(cur.fetchone())

def list_complaints(cur, uid):
    cur.execute("""SELECT id, booking_id, kind, details, status, created_at, outcome FROM complaints
                    WHERE reporter_id = %s ORDER BY created_at DESC LIMIT 100""", (str(uid),))
    return [complaint_json(r) for r in cur.fetchall()]

def decide_complaint(cur, complaint_id, officer_id, status, outcome):
    if status not in cr.COMPLAINT_DECISIONS: raise CaseError("BAD_REQUEST", "Decision must be resolved or dismissed.")
    if len((outcome or "").strip()) < 3: raise CaseError("BAD_REQUEST", "Write the outcome (at least 3 characters).")
    cur.execute("SELECT id, reporter_id, status FROM complaints WHERE id = %s FOR UPDATE", (str(complaint_id),))
    c = cur.fetchone()
    if not c: raise CaseError("NOT_FOUND", "Complaint not found")
    if str(c["reporter_id"]) == str(officer_id): raise CaseError("FORBIDDEN", "You cannot decide your own complaint.")
    if c["status"] != "open": raise CaseError("NOT_ALLOWED", "This complaint was already decided.")
    cur.execute("UPDATE complaints SET status=%s, outcome=%s, decided_by=%s, decided_at=now() WHERE id=%s", (status, outcome.strip(), str(officer_id), str(complaint_id)))
    notifier.notify(cur, c["reporter_id"], "complaint.decided", status=status, outcome=outcome.strip())
    return {"id": str(complaint_id), "status": status}

# ---------------- no-shows ----------------
def no_show_json(r, uid, now=None):
    now = now or _now()
    role = "reporter" if str(r["reporter_id"]) == str(uid) else "accused"
    final = r["status"] in ("confirmed", "dismissed")
    return {"id": str(r["id"]), "bookingId": str(r["booking_id"]), "myRole": role, "status": r["status"], "details": r["details"], "createdAt": _iso(r["created_at"]),
            "canRespond": cr.can_respond(r["status"], role if role == "accused" else None),
            "canAppeal": cr.can_appeal(r["status"], role if role == "accused" else None, r["decided_at"], r["appealed_at"], now),
            "decision": r["decision_note"] if final else None}

_NS_COLS = "n.id, n.booking_id, n.status, n.details, n.created_at, n.reporter_id, n.accused_id, n.decided_at, n.appealed_at, n.decision_note"

def list_no_shows(cur, uid):
    cur.execute(f"SELECT {_NS_COLS} FROM no_shows n WHERE n.reporter_id = %s OR n.accused_id = %s ORDER BY n.created_at DESC LIMIT 100", (str(uid), str(uid)))
    return [no_show_json(r, uid) for r in cur.fetchall()]

def create_no_show(cur, uid, booking_id, details, evidence_key=None, evidence_mime=None, now=None):
    now = now or _now()
    cur.execute("""SELECT b.id, b.state, b.student_id, o.provider_id, o.departure_at, o.origin_name, o.destination_name
                     FROM bookings b JOIN ride_offers o ON o.id = b.offer_id WHERE b.id = %s FOR UPDATE OF b""", (str(booking_id),))
    b = cur.fetchone()
    if not b or _role(uid, b["student_id"], b["provider_id"]) is None: raise CaseError("NOT_FOUND", "Booking not found")
    cur.execute("SELECT 1 FROM trips WHERE booking_id = %s", (str(booking_id),))
    ok, code = cr.can_report(b["state"], cur.fetchone() is not None, b["departure_at"], now)
    if not ok: raise CaseError(code, cr.report_message(code))
    cur.execute("SELECT 1 FROM no_shows WHERE booking_id = %s", (str(booking_id),))
    if cur.fetchone(): raise CaseError("ALREADY_REPORTED", "A no-show was already reported for this booking.")
    accused = b["provider_id"] if str(uid) == str(b["student_id"]) else b["student_id"]
    cur.execute("""INSERT INTO no_shows(booking_id, accused_id, reporter_id, details, evidence_key, evidence_mime)
                   VALUES(%s,%s,%s,%s,%s,%s) RETURNING id""", (str(booking_id), str(accused), str(uid), details, evidence_key, evidence_mime))
    nid = cur.fetchone()["id"]
    notifier.notify(cur, accused, "noshow.reported", origin=b["origin_name"], destination=b["destination_name"])
    return nid

def _lock(cur, no_show_id):
    cur.execute("""SELECT n.*, o.origin_name, o.destination_name FROM no_shows n JOIN bookings b ON b.id = n.booking_id
                     JOIN ride_offers o ON o.id = b.offer_id WHERE n.id = %s FOR UPDATE OF n""", (str(no_show_id),))
    return cur.fetchone()

def respond(cur, no_show_id, uid, text):
    n = _lock(cur, no_show_id)
    if not n or str(n["accused_id"]) != str(uid): raise CaseError("NOT_FOUND", "Report not found")     # only the reported person responds
    if not cr.can_respond(n["status"], "accused"): raise CaseError("NOT_ALLOWED", "This report cannot be answered now.")
    cur.execute("UPDATE no_shows SET status='responded', response=%s, responded_at=now() WHERE id=%s", (text.strip(), str(no_show_id)))

def appeal(cur, no_show_id, uid, text, now=None):
    n = _lock(cur, no_show_id)
    if not n or str(n["accused_id"]) != str(uid): raise CaseError("NOT_FOUND", "Report not found")
    if not cr.can_appeal(n["status"], "accused", n["decided_at"], n["appealed_at"], now or _now()):
        raise CaseError("NOT_ALLOWED", "This decision cannot be appealed (only once, within 7 days of a confirmed decision).")
    cur.execute("UPDATE no_shows SET status='appealed', appeal_text=%s, appealed_at=now() WHERE id=%s", (text.strip(), str(no_show_id)))

def _maybe_suspend(cur, user_id, officer_id, now):
    """Three counted confirmed no-shows inside the window -> two-month suspension (FR-049)."""
    cur.execute("SELECT (suspended_until IS NOT NULL AND suspended_until > now()) AS active FROM users WHERE id = %s FOR UPDATE", (str(user_id),))
    u = cur.fetchone()
    cur.execute("SELECT id, status, decided_at, suspension_applied_at FROM no_shows WHERE accused_id = %s AND status = 'confirmed' AND suspension_applied_at IS NULL", (str(user_id),))
    ids = cr.countable_ids(cur.fetchall(), now)
    if not u or u["active"] or not cr.should_suspend(len(ids)):
        return {}
    cur.execute("UPDATE no_shows SET suspension_applied_at = now() WHERE id = ANY(%s::uuid[])", ([str(i) for i in ids],))
    cur.execute("UPDATE users SET suspended_until = now() + interval '2 months', suspension_reason = 'no_show' WHERE id = %s RETURNING suspended_until", (str(user_id),))
    until = cur.fetchone()["suspended_until"]
    cur.execute("INSERT INTO audit_log(actor_id, action, record_type, record_id, reason) VALUES(%s,'account.suspend_no_show','user',%s,'3 confirmed no-shows')", (str(officer_id), str(user_id)))
    notifier.notify(cur, user_id, "account.suspended", until=until.date().isoformat(), reason="three confirmed no-shows")
    return {"suspended": True}

def _lift(cur, user_id, officer_id, batch):
    """A no-show that caused a suspension was overturned on appeal: lift it and let the others count again."""
    cur.execute("UPDATE users SET suspended_until = NULL, suspension_reason = NULL WHERE id = %s AND suspension_reason = 'no_show' RETURNING id", (str(user_id),))
    lifted = cur.fetchone()
    cur.execute("UPDATE no_shows SET suspension_applied_at = NULL WHERE accused_id = %s AND suspension_applied_at = %s", (str(user_id), batch))
    if lifted:
        cur.execute("INSERT INTO audit_log(actor_id, action, record_type, record_id, reason) VALUES(%s,'account.reactivate_appeal','user',%s,'no-show overturned on appeal')", (str(officer_id), str(user_id)))
        notifier.notify(cur, user_id, "account.reactivated")
        return {"reactivated": True}
    return {}

def decide_no_show(cur, no_show_id, officer_id, decision, note, now=None):
    now = now or _now()
    if decision not in cr.NO_SHOW_DECISIONS: raise CaseError("BAD_REQUEST", "Decision must be confirmed or dismissed.")
    if len((note or "").strip()) < 3: raise CaseError("BAD_REQUEST", "Write a reason for the decision (at least 3 characters).")
    n = _lock(cur, no_show_id)
    if not n: raise CaseError("NOT_FOUND", "Report not found")
    if str(officer_id) in (str(n["reporter_id"]), str(n["accused_id"])): raise CaseError("FORBIDDEN", "You cannot decide a report you are part of.")
    if not cr.can_decide(n["status"], n["created_at"], now): raise CaseError("NOT_ALLOWED", "This report is not ready for a decision yet.")
    cur.execute("UPDATE no_shows SET status=%s, decision_note=%s, decided_by=%s, decided_at=now() WHERE id=%s", (decision, note.strip(), str(officer_id), str(no_show_id)))
    effect = {}
    if decision == "confirmed":
        effect = _maybe_suspend(cur, n["accused_id"], officer_id, now)
    elif n["suspension_applied_at"] is not None:
        effect = _lift(cur, n["accused_id"], officer_id, n["suspension_applied_at"])
    for person in (n["reporter_id"], n["accused_id"]):
        notifier.notify(cur, person, "noshow.decided", status=decision, origin=n["origin_name"], destination=n["destination_name"], note=note.strip())
    return {"id": str(no_show_id), "status": decision, **effect}
