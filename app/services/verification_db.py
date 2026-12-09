"""Applies the verification rules to the database. Owner: Tamim (Weeks 4-5). Needs only a psycopg2 cursor.
recompute() is the ONE place that sets users.identity_status and rider_profiles.rider_status, so the offer gate,
search and bookings (which read those columns) always agree with the reviewed documents."""
from datetime import date
from . import verification_rules as rules

def recompute(cur, user_id):
    """Returns {'identity': (old, new), 'rider': (old, new)} for whatever changed."""
    uid = str(user_id)
    cur.execute("SELECT id, category, identity_status FROM users WHERE id=%s FOR UPDATE", (uid,))
    u = cur.fetchone()
    if not u:
        return {}
    cur.execute("SELECT id, doc_type, status, expires_on, uploaded_at FROM verification_documents WHERE user_id=%s", (uid,))
    docs = cur.fetchall()
    table, col = ("student_profiles", "institution_email_verified_at") if u["category"] == "student" else ("professional_profiles", "official_email_verified_at")
    cur.execute(f"SELECT {col} IS NOT NULL AS ok FROM {table} WHERE user_id=%s", (uid,))
    row = cur.fetchone()
    today, changes = date.today(), {}

    new_id = rules.identity_status(u["category"], docs, bool(row and row["ok"]), today, current=u["identity_status"])
    if new_id != u["identity_status"]:
        cur.execute("UPDATE users SET identity_status=%s WHERE id=%s", (new_id, uid))
        changes["identity"] = (u["identity_status"], new_id)

    cur.execute("SELECT id FROM vehicles WHERE owner_id=%s", (uid,))
    vehicle = cur.fetchone()
    if vehicle or any(d["doc_type"] in rules.RIDER_DOC_TYPES for d in docs):
        cur.execute("SELECT rider_status FROM rider_profiles WHERE user_id=%s", (uid,))
        rp = cur.fetchone()
        old = rp["rider_status"] if rp else None
        new = rules.rider_status(docs, bool(vehicle), today)
        latest = rules.latest_by_type(docs)
        lic, bike = latest.get("licence"), latest.get("bike_reg")
        lic_exp = lic["expires_on"] if lic and lic["status"] == "verified" else None
        cur.execute("""INSERT INTO rider_profiles(user_id, rider_status, licence_expiry, service_on) VALUES(%s,%s,%s,false)
                       ON CONFLICT (user_id) DO UPDATE SET rider_status = EXCLUDED.rider_status,
                           licence_expiry = EXCLUDED.licence_expiry,
                           service_on = CASE WHEN EXCLUDED.rider_status = 'verified' THEN rider_profiles.service_on ELSE false END""",
                    (uid, new, lic_exp))                  # not verified -> Service goes OFF (FR-014)
        if vehicle and bike and bike["status"] == "verified":
            cur.execute("UPDATE vehicles SET registration_expiry=%s WHERE id=%s", (bike["expires_on"], vehicle["id"]))
        if old != new:
            changes["rider"] = (old, new)
    return changes

def expire_overdue(cur, user_id=None):
    """Verified documents past their expiry date become 'reverification_required' (FR-010). Returns {user_id: changes}."""
    sql = ("UPDATE verification_documents SET status='reverification_required' "
           "WHERE status='verified' AND expires_on IS NOT NULL AND expires_on < current_date")
    params = ()
    if user_id:
        sql, params = sql + " AND user_id=%s", (str(user_id),)
    cur.execute(sql + " RETURNING user_id", params)
    out = {}
    for uid in sorted({str(r["user_id"]) for r in cur.fetchall()}):
        ch = recompute(cur, uid)
        if ch:
            out[uid] = ch
    return out
