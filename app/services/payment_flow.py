"""Orchestrates gateway + database for payments. Owner: Sarwar (Week 5).
Gateway calls happen OUTSIDE database transactions (a slow network call never holds locks)."""
import logging
from ..db import audit, fetch_all, fetch_one, tx
from . import bkash_client as gw, booking_rules, notifier, payment_rules as pr

log = logging.getLogger("ridevai")

def _notify(cur, info):
    r, args = info.get("result"), {"amount": info.get("amount"), "origin": info.get("origin_name"), "destination": info.get("destination_name")}
    if r == "confirmed":
        notifier.notify(cur, info["student_id"], "payment.confirmed", **args)
        notifier.notify(cur, info["provider_id"], "booking.confirmed", origin=args["origin"], destination=args["destination"])
    elif r == "failed":
        notifier.notify(cur, info["student_id"], "payment.failed", **args)
    elif r in ("double_paid", "confirmed_no_booking"):
        notifier.notify(cur, info["student_id"], "payment.refund_pending", **args)

def reconcile_attempt(attempt_id, cb_status=None, execute=False):
    """Ask bKash what really happened and record it. Safe to call many times (duplicate callbacks, retries, jobs)."""
    a = fetch_one("SELECT id, state, gateway_payment_id, amount_bdt, attempt_key FROM payment_attempts WHERE id=%s", (str(attempt_id),))
    if not a:
        return {"result": "missing"}
    if a["state"] != "initiated" or not a["gateway_payment_id"]:
        return {"result": "already"}
    try:
        if execute:
            try:
                gw.execute_payment(a["gateway_payment_id"])
            except gw.GatewayError as e:
                log.warning("bKash execute failed for %s: %s", a["id"], e)      # the status query below decides
        resp = gw.query_payment(a["gateway_payment_id"])
    except gw.GatewayError as e:
        log.warning("bKash not reachable for %s: %s", a["id"], e)
        return {"result": "wait"}
    decision = pr.decide(cb_status, pr.gateway_outcome(resp), resp, a["amount_bdt"], a["attempt_key"])
    if decision == "wait":
        return {"result": "wait"}
    if decision == "mismatch":
        log.error("bKash amount/invoice mismatch for attempt %s", a["id"])
        with tx() as cur:
            audit(cur, None, "payment.mismatch", "payment_attempt", a["id"], "gateway amount or invoice differs from ours")
        return {"result": "mismatch"}
    with tx() as cur:
        info = pr.apply_outcome(cur, a["id"], decision, resp.get("trxID"), booking_rules.confirm_booking)
        if info["result"] != "already":
            audit(cur, None, f"payment.{info['result']}", "payment_attempt", a["id"])
            _notify(cur, info)
    return info

def reconcile_stale(limit=50, min_age_seconds=120, max_age_hours=24):
    """Re-check payments that never got a callback. Attempts still unpaid after max_age_hours are closed as failed.
    ASK bKash how long a payment session stays valid and set max_age_hours accordingly."""
    rows = fetch_all("""SELECT id FROM payment_attempts
                         WHERE state='initiated' AND gateway_payment_id IS NOT NULL
                           AND created_at < now() - make_interval(secs => %s) AND created_at > now() - make_interval(hours => %s)
                         ORDER BY created_at LIMIT %s""", (min_age_seconds, max_age_hours, limit))
    counts = {}
    for r in rows:
        res = reconcile_attempt(r["id"], cb_status=None, execute=True)["result"]
        counts[res] = counts.get(res, 0) + 1
    with tx() as cur:
        cur.execute("""UPDATE payment_attempts SET state='failed' WHERE state='initiated'
                          AND ((gateway_payment_id IS NULL AND created_at < now() - interval '10 minutes')
                               OR created_at <= now() - make_interval(hours => %s))""", (max_age_hours,))
        counts["closed_as_failed"] = cur.rowcount
    return counts
