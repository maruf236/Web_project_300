"""JWT auth + backend-enforced RBAC (FR-002, SRS section 4)."""
from datetime import datetime, timedelta, timezone
from functools import wraps
import jwt
from flask import request, g
from .config import Config
from .db import fetch_one
from .errors import HttpError

def sign_token(user_id):
    exp = datetime.now(timezone.utc) + timedelta(hours=8)
    return jwt.encode({"sub": str(user_id), "exp": exp}, Config.JWT_SECRET, algorithm="HS256")

def require_auth(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        h = request.headers.get("Authorization", "")
        if not h.startswith("Bearer "):
            raise HttpError(401, "Login required")
        try:
            payload = jwt.decode(h[7:], Config.JWT_SECRET, algorithms=["HS256"])
        except jwt.PyJWTError:
            raise HttpError(401, "Invalid token")
        # load fresh each request so suspension/verification changes apply immediately
        user = fetch_one("SELECT * FROM users WHERE id=%s", (payload["sub"],))
        if not user:
            raise HttpError(401, "Account not found")
        su = user["suspended_until"]
        if su and su > datetime.now(timezone.utc):
            raise HttpError(403, "Account suspended", "SUSPENDED")
        g.user = user
        return fn(*a, **kw)
    return wrapper

def require_contact_verified(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        u = g.user
        if not (u["email_verified_at"] and u["phone_verified_at"]):
            raise HttpError(403, "Verify email and phone OTP first", "CONTACT_UNVERIFIED")
        return fn(*a, **kw)
    return wrapper

def require_verified_identity(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if g.user["identity_status"] != "verified":
            raise HttpError(403, "Identity not verified", "IDENTITY_UNVERIFIED")
        return fn(*a, **kw)
    return wrapper

def require_category(*cats):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if g.user["category"] not in cats:
                raise HttpError(403, "Not allowed for your account type")
            return fn(*a, **kw)
        return wrapper
    return deco

def require_staff(*roles):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            if g.user["staff_role"] not in roles:
                raise HttpError(403, "Insufficient role")
            return fn(*a, **kw)
        return wrapper
    return deco
