"""Payment decisions (FR-033, FR-034, AT-10, AT-11). Owner: Sarwar (Week 5). No Flask. apply_outcome() needs only a cursor.

TRUST RULE: only bKash's own answer, fetched by OUR SERVER, can confirm a payment. The browser URL (callback
parameters), a typed transaction id, or anything the client sends is never proof of payment."""
from decimal import Decimal, InvalidOperation

SUCCESS = {"success"}
FAILED = {"failure", "failed", "fail", "cancel", "cancelled", "canceled"}

def norm_status(s):
    return str(s or "").strip().lower()

def gateway_outcome(resp):
    """'completed' | 'failed' | 'pending'. Only an explicit answer counts as failed; an unknown answer or an error
    code (for example an expired token) stays 'pending' so a paid customer is never marked as failed by mistake."""
    if not isinstance(resp, dict):
        return "pending"
    status = str(resp.get("transactionStatus") or "")
    if str(resp.get("statusCode") or "") == "0000" and status == "Completed":
        return "completed"
    if status in ("Failed", "Cancelled", "Expired"):
        return "failed"
    return "pending"

def amounts_match(resp, attempt_amount, attempt_key):
    """The amount and invoice bKash reports must be the ones WE created (we set the amount, never the client)."""
    if resp.get("amount") is not None:
        try:
            if Decimal(str(resp["amount"])) != Decimal(str(attempt_amount)):
                return False
        except InvalidOperation:
            return False
    return resp.get("merchantInvoiceNumber") is None or str(resp["merchantInvoiceNumber"]) == str(attempt_key)

def decide(cb_status, outcome, resp, attempt_amount, attempt_key):
    """'confirm' | 'fail' | 'mismatch' | 'wait'."""
    if outcome == "completed":
        return "confirm" if amounts_match(resp, attempt_amount, attempt_key) else "mismatch"
    if outcome == "failed" or norm_status(cb_status) in FAILED:
        return "fail"
    return "wait"

def apply_outcome(cur, attempt_id, decision, trx_id, confirm_fn):
    """Writes the result in ONE transaction. The attempt row is locked, so two simultaneous callbacks for the same
    payment are handled one after the other and the second only sees 'already' (AT-11).
    confirm_fn(cur, booking_id) is booking_rules.confirm_booking."""
    cur.execute("""SELECT pa.id, pa.booking_id, pa.state, pa.amount_bdt, b.student_id, o.provider_id, o.origin_name, o.destination_name
                     FROM payment_attempts pa JOIN bookings b ON b.id = pa.booking_id JOIN ride_offers o ON o.id = b.offer_id
                    WHERE pa.id = %s FOR UPDATE OF pa""", (str(attempt_id),))
    a = cur.fetchone()
    if not a:
        return {"result": "missing"}
    info = {k: a[k] for k in ("booking_id", "student_id", "provider_id", "origin_name", "destination_name")}
    info["amount"] = a["amount_bdt"]
    if a["state"] != "initiated":
        return {**info, "result": "already"}
    if decision == "fail":
        cur.execute("UPDATE payment_attempts SET state='failed' WHERE id=%s", (str(attempt_id),))
        return {**info, "result": "failed"}
    cur.execute("SELECT 1 FROM payment_attempts WHERE booking_id=%s AND state='confirmed'", (str(a["booking_id"]),))
    if cur.fetchone():                      # the booking was already paid by another attempt: money must go back
        cur.execute("UPDATE payment_attempts SET state='failed', needs_refund=true, gateway_trx_id=%s WHERE id=%s", (trx_id, str(attempt_id)))
        return {**info, "result": "double_paid"}
    cur.execute("UPDATE payment_attempts SET state='confirmed', gateway_trx_id=%s WHERE id=%s", (trx_id, str(attempt_id)))
    if confirm_fn(cur, a["booking_id"]) is None:   # hold already released or booking cancelled: money must go back (OR-03)
        cur.execute("UPDATE payment_attempts SET needs_refund=true WHERE id=%s", (str(attempt_id),))
        return {**info, "result": "confirmed_no_booking"}
    return {**info, "result": "confirmed"}
