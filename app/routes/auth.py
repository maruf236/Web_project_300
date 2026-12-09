import hashlib, logging, os, re, secrets
import bcrypt
from flask import Blueprint, request, jsonify, g
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Literal, Optional
from .. import limiter
from ..config import Config
from ..db import tx, fetch_one, audit
from ..errors import HttpError
from ..security import sign_token, require_auth

bp = Blueprint("auth", __name__)
log = logging.getLogger("ridevai")
_DUMMY = bcrypt.hashpw(b"x", bcrypt.gensalt(12))

def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def norm_phone(p): return "+88" + re.sub(r"^(\+?88)", "", p)
# Email uses SMTP when NOTIFY_MODE=smtp (see .env.example), otherwise it is only logged.
# SMS has no approved provider yet (FR-043): OTP codes are only logged until send_sms is replaced.
from ..services.notifier import send_email as _smtp_email, send_sms
def send_email(to, subject, body):
    try:
        _smtp_email(to, subject, body)
    except Exception:   # the account is already saved; a mail failure must not turn into a 500
        log.exception("could not send email to %s", to)

class RegisterIn(BaseModel):
    category: Literal["student", "professional"]
    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str
    password: str = Field(min_length=10, max_length=128)
    consent: Literal[True]
    institution: Optional[str] = Field(default=None, max_length=200)
    student_id_no: Optional[str] = Field(default=None, max_length=50)
    employer: Optional[str] = Field(default=None, max_length=200)

    @field_validator("phone")
    @classmethod
    def _phone(cls, v):
        if not re.fullmatch(r"(\+?88)?01[3-9]\d{8}", v):
            raise ValueError("Invalid Bangladesh mobile number")
        return v

def public_user(u):
    return {"id": str(u["id"]), "category": u["category"], "fullName": u["full_name"], "email": u["email"],
            "phone": u["phone"], "emailVerified": bool(u["email_verified_at"]),
            "phoneVerified": bool(u["phone_verified_at"]), "identityStatus": u["identity_status"],
            "staffRole": u["staff_role"]}

@bp.post("/register")
@limiter.limit("30 per 15 minutes")
def register():
    d = RegisterIn.model_validate(request.get_json(silent=True) or {})
    email = d.email.lower()
    if d.category == "student" and not email.endswith(Config.STUDENT_DOMAINS):
        raise HttpError(400, "Students must register with an institutional email (.ac.bd / .edu.bd)")
    pw_hash = bcrypt.hashpw(d.password.encode(), bcrypt.gensalt(12)).decode()
    token = secrets.token_hex(32)
    with tx() as cur:
        cur.execute("""INSERT INTO users(category,full_name,email,phone,password_hash)
                       VALUES(%s,%s,%s,%s,%s) RETURNING id""",
                    (d.category, d.full_name, email, norm_phone(d.phone), pw_hash))
        uid = cur.fetchone()["id"]
        if d.category == "student":
            cur.execute("INSERT INTO student_profiles(user_id,institution,student_id_no,institution_email) VALUES(%s,%s,%s,%s)",
                        (uid, d.institution, d.student_id_no, email))
        else:
            cur.execute("INSERT INTO professional_profiles(user_id,employer,official_email) VALUES(%s,%s,%s)",
                        (uid, d.employer, email))
        cur.execute("INSERT INTO email_tokens(token_hash,user_id,expires_at) VALUES(%s,%s,now()+interval '24 hours')",
                    (sha(token), uid))
        audit(cur, uid, "user.register", "user", uid)
    front = os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
    send_email(email, "Verify your RIDEVAI email",
               f"Open this link to verify your email:\n{front}/verify-email?token={token}\n\nOr paste this code on the verify page: {token}")
    return jsonify(id=str(uid), message="Registered. Verify email and phone OTP."), 201

@bp.post("/verify-email")
@limiter.limit("30 per 15 minutes")
def verify_email():
    token = (request.get_json(silent=True) or {}).get("token", "")
    if not re.fullmatch(r"[0-9a-f]{64}", str(token)):
        raise HttpError(400, "Invalid or expired token")
    with tx() as cur:
        cur.execute("""UPDATE email_tokens SET used_at=now()
                       WHERE token_hash=%s AND used_at IS NULL AND expires_at>now() RETURNING user_id""", (sha(token),))
        row = cur.fetchone()
        if not row:
            raise HttpError(400, "Invalid or expired token")
        uid = row["user_id"]
        cur.execute("UPDATE users SET email_verified_at=now() WHERE id=%s", (uid,))
        # institutional/official email check is separate from identity review (FR-006)
        cur.execute("UPDATE student_profiles SET institution_email_verified_at=now() WHERE user_id=%s", (uid,))
        cur.execute("UPDATE professional_profiles SET official_email_verified_at=now() WHERE user_id=%s", (uid,))
    return jsonify(ok=True)

@bp.post("/login")
@limiter.limit("30 per 15 minutes")
def login():
    b = request.get_json(silent=True) or {}
    email, password = str(b.get("email", "")).lower(), str(b.get("password", ""))
    u = fetch_one("SELECT * FROM users WHERE lower(email)=%s", (email,))
    stored = u["password_hash"].encode() if u else _DUMMY   # always run bcrypt: no user enumeration by timing
    ok = bcrypt.checkpw(password.encode(), stored)
    if not u or not ok:
        raise HttpError(401, "Invalid email or password")
    return jsonify(token=sign_token(u["id"]), user=public_user(u))

@bp.post("/otp/send")
@require_auth
@limiter.limit("3 per 10 minutes")
def otp_send():
    code = f"{secrets.randbelow(1_000_000):06d}"
    uid = g.user["id"]
    with tx() as cur:
        cur.execute("INSERT INTO otp_codes(user_id,code_hash,expires_at) VALUES(%s,%s,now()+interval '5 minutes')",
                    (uid, sha(code + str(uid))))
    send_sms(g.user["phone"], f"RIDEVAI OTP: {code}")
    return jsonify(ok=True, expiresInSeconds=300)

@bp.post("/otp/verify")
@require_auth
def otp_verify():
    code = str((request.get_json(silent=True) or {}).get("code", ""))
    if not re.fullmatch(r"\d{6}", code):
        raise HttpError(400, "OTP must be 6 digits")
    uid = g.user["id"]
    with tx() as cur:
        cur.execute("""SELECT id,code_hash,attempts FROM otp_codes
                       WHERE user_id=%s AND used_at IS NULL AND expires_at>now() ORDER BY id DESC LIMIT 1
                       FOR UPDATE""", (uid,))
        o = cur.fetchone()
        if not o or o["attempts"] >= 5:
            raise HttpError(400, "OTP expired or too many attempts")
        if not secrets.compare_digest(o["code_hash"], sha(code + str(uid))):
            cur.execute("UPDATE otp_codes SET attempts=attempts+1 WHERE id=%s", (o["id"],))
            bad = True
        else:
            cur.execute("UPDATE otp_codes SET used_at=now() WHERE id=%s", (o["id"],))
            cur.execute("UPDATE users SET phone_verified_at=now() WHERE id=%s", (uid,))
            bad = False
    if bad:   # attempt counter commits before we report failure
        raise HttpError(400, "Incorrect OTP")
    return jsonify(ok=True)

@bp.get("/me")
@require_auth
def me():
    rp = fetch_one("SELECT rider_status, service_on FROM rider_profiles WHERE user_id=%s", (g.user["id"],))
    out = public_user(g.user)
    out["riderStatus"] = rp["rider_status"] if rp else "not_started"      # lets the screens show Service ON/OFF without guessing
    out["serviceOn"] = bool(rp and rp["service_on"])
    return jsonify(out)
