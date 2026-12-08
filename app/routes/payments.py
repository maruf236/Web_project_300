"""bKash payments (UC-011, FR-029, FR-032..FR-034). Owner: Sarwar (Week 5). bKash is the ONLY payment method."""
import logging, os, uuid
from uuid import UUID
from flask import Blueprint, jsonify, g, redirect, request
from pydantic import BaseModel
from .. import limiter
from ..db import audit, fetch_all, fetch_one, tx
from ..errors import HttpError
from ..security import require_auth, require_category, require_contact_verified, require_staff, require_verified_identity
from ..services import bkash_client as gw, booking_rules, notifier, payment_flow, payment_rules as pr

bp = Blueprint("payments", __name__)
log = logging.getLogger("ridevai")
_front = lambda: os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/")
_callback = lambda: os.getenv("PUBLIC_BACKEND_URL", "http://localhost:4000").rstrip("/") + "/api/payments/bkash/callback"

class CreateIn(BaseModel):
    booking_id: UUID

@bp.post("/bkash/create")
@require_auth
@require_category("student")
@require_contact_verified
@require_verified_identity
@limiter.limit("20 per hour")
def create():
    """Start paying for MY pending booking. The amount is the booking fare stored on the server, never from the client."""
    d = CreateIn.model_validate(request.get_json(silent=True) or {})
    key = "RV-" + uuid.uuid4().hex[:24]            # merchantInvoiceNumber: unique per attempt
    with tx() as cur:
        cur.execute("""SELECT id, student_id, state, fare_bdt, hold_expires_at > now() AS hold_ok, offer_id
                         FROM bookings WHERE id=%s FOR UPDATE""", (str(d.booking_id),))
        b = cur.fetchone()
        if not b or str(b["student_id"]) != str(g.user["id"]):
            raise HttpError(404, "Booking not found")
        if b["state"] != "pending":
            raise HttpError(409, "This booking is not waiting for payment", "BOOKING_NOT_PENDING")
        if not b["hold_ok"]:
            raise HttpError(409, "Your seat hold has expired. Please book again.", "HOLD_EXPIRED")
        cur.execute("SELECT 1 FROM payment_attempts WHERE booking_id=%s AND state='confirmed'", (str(b["id"]),))
        if cur.fetchone():
            raise HttpError(409, "This booking is already paid", "ALREADY_PAID")
        if b["fare_bdt"] <= 0:                       # provider charges zero (FR-031): nothing to pay, confirm directly
            cur.execute("""INSERT INTO payment_attempts(booking_id, attempt_key, amount_bdt, state) VALUES(%s,%s,0,'confirmed')""", (str(b["id"]), key))
            booking_rules.confirm_booking(cur, b["id"])
            audit(cur, g.user["id"], "payment.free_booking", "booking", b["id"])
            return jsonify(attemptKey=key, bkashURL=f"{_front()}/payment/result?bookingId={b['id']}", free=True)
        cur.execute("INSERT INTO payment_attempts(booking_id, attempt_key, amount_bdt) VALUES(%s,%s,%s) RETURNING id", (str(b["id"]), key, b["fare_bdt"]))
        attempt_id, amount = cur.fetchone()["id"], b["fare_bdt"]
    try:
        r = gw.create_payment(amount, key, _callback(), str(g.user["id"]))
    except gw.GatewayError as e:
        log.error("bKash create failed: %s", e)
        with tx() as cur:
            cur.execute("UPDATE payment_attempts SET state='failed' WHERE id=%s", (str(attempt_id),))
        raise HttpError(502, "The payment service is not available right now. Please try again later.", "GATEWAY_UNAVAILABLE")
    with tx() as cur:
        cur.execute("UPDATE payment_attempts SET gateway_payment_id=%s WHERE id=%s", (r["payment_id"], str(attempt_id)))
        audit(cur, g.user["id"], "payment.create", "payment_attempt", attempt_id)
    return jsonify(attemptKey=key, bkashURL=r["bkash_url"])

@bp.get("/bkash/callback")
def callback():
    """bKash sends the customer's BROWSER here with ?paymentID=..&status=success|failure|cancel (no login).
    The status in the URL is only a hint: the server asks bKash itself. Duplicate callbacks are harmless (AT-11)."""
    pid, status = (request.args.get("paymentID") or "").strip()[:100], request.args.get("status")
    a = fetch_one("SELECT id, booking_id FROM payment_attempts WHERE gateway_payment_id=%s", (pid,)) if pid else None
    if a:
        try:
            payment_flow.reconcile_attempt(a["id"], cb_status=status, execute=pr.norm_status(status) in pr.SUCCESS)
        except Exception:
            log.exception("payment callback failed for attempt %s", a["id"])     # the job will retry; the customer still gets redirected
    return redirect(f"{_front()}/payment/result?bookingId={a['booking_id'] if a else ''}", code=302)

@bp.get("/status")
@require_auth
def status():
    """State of the payment for MY booking: confirmed beats any other attempt, otherwise the newest attempt."""
    bid = request.args.get("booking_id", "")
    try:
        UUID(bid)
    except ValueError:
        raise HttpError(400, "booking_id is required")
    r = fetch_one("""SELECT pa.state, pa.amount_bdt FROM payment_attempts pa JOIN bookings b ON b.id = pa.booking_id
                      WHERE pa.booking_id=%s AND b.student_id=%s
                      ORDER BY (pa.state='confirmed') DESC, pa.created_at DESC LIMIT 1""", (bid, str(g.user["id"])))
    if not r:
        raise HttpError(404, "No payment found for this booking")
    return jsonify(state=r["state"], amountBdt=str(r["amount_bdt"]))

@bp.get("/mine")
@require_auth
def mine():
    rows = fetch_all("""SELECT pa.id, pa.booking_id, pa.amount_bdt, pa.currency, pa.state, pa.created_at, pa.gateway_trx_id,
                               pa.gateway_payment_id, o.origin_name, o.destination_name
                          FROM payment_attempts pa JOIN bookings b ON b.id = pa.booking_id JOIN ride_offers o ON o.id = b.offer_id
                         WHERE b.student_id=%s ORDER BY pa.created_at DESC LIMIT 100""", (str(g.user["id"]),))
    return jsonify([{"id": str(r["id"]), "bookingId": str(r["booking_id"]), "amountBdt": str(r["amount_bdt"]), "currency": r["currency"],
                     "state": r["state"], "createdAt": r["created_at"].isoformat(), "origin": r["origin_name"], "destination": r["destination_name"],
                     "gatewayPaymentId": r["gateway_trx_id"] or r["gateway_payment_id"]} for r in rows])

@bp.post("/reconcile")
@require_auth
@require_staff("payment_reviewer", "admin")
def reconcile():
    """Re-check payments that never got a callback (the scheduled job does the same)."""
    return jsonify(payment_flow.reconcile_stale())
