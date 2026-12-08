"""Notification engine (FR-042, FR-043). Owner: Sarwar (Week 4). Needs only a psycopg2 cursor (no Flask).

notify(cur, user_id, event, **vars) writes one row per channel into `notifications`:
  in_app -> stored as already sent (the app shows it in the notification centre)
  email / sms -> stored as QUEUED (sent_at is NULL); dispatch_pending() sends them later.
Call notify() INSIDE the same transaction as the change it reports, so a rolled-back change sends nothing.
Email uses SMTP when NOTIFY_MODE=smtp, otherwise it is only logged. No SMS provider is approved yet (FR-043),
so SMS is only logged until one is chosen: replace send_sms() when that happens.
"""
import logging, os, smtplib
from email.message import EmailMessage

log = logging.getLogger("ridevai")
MAX_ATTEMPTS = 5

# event: (title, text template, channels)
EVENTS = {
    "verification.verified": ("Verification approved", "Your {what} was approved.", ("in_app", "email")),
    "verification.rejected": ("Verification rejected", "Your {what} was rejected. Reason: {reason}", ("in_app", "email")),
    "verification.reverification_required": ("Re-verification required", "Your {what} has expired or needs checking again. Please submit it again.", ("in_app", "email")),
    "booking.created": ("New booking", "A student booked your ride {origin} to {destination}.", ("in_app", "email")),
    "booking.confirmed": ("Booking confirmed", "The booking for {origin} to {destination} is confirmed.", ("in_app", "sms", "email")),
    "booking.cancelled": ("Booking cancelled", "{text}", ("in_app",)),     # written by booking_rules.cancel_booking
    "payment.confirmed": ("Payment received", "We received BDT {amount} for {origin} to {destination}.", ("in_app", "sms", "email")),
    "payment.failed": ("Payment failed", "Your payment of BDT {amount} for {origin} to {destination} did not complete.", ("in_app", "email")),
    "trip.started": ("Ride started", "Your ride {origin} to {destination} has started.", ("in_app",)),
    "trip.completed": ("Ride completed", "Your ride {origin} to {destination} is complete.", ("in_app", "email")),
    "trip.review_required": ("Trip needs a review", "The end of your ride {origin} to {destination} was not confirmed. A reviewer will check it.", ("in_app", "email")),
    "complaint.decided": ("Complaint decided", "Your complaint was {status}. {outcome}", ("in_app", "email")),
    "noshow.reported": ("No-show report", "A no-show was reported for your booking {origin} to {destination}. Please respond in the app.", ("in_app", "email")),
    "noshow.decided": ("No-show decision", "The no-show report for {origin} to {destination} was {status}. {note}", ("in_app", "email")),
    "account.suspended": ("Account suspended", "Your account is suspended until {until}. Reason: {reason}", ("in_app", "email", "sms")),
    "account.reactivated": ("Account reactivated", "Your account is active again.", ("in_app", "email")),
    "payment.refunded": ("Payment refunded", "BDT {amount} for {origin} to {destination} was refunded.", ("in_app", "email")),
    "payment.refund_pending": ("Refund pending", "We received BDT {amount} but the booking for {origin} to {destination} is no longer active. A refund will be arranged.", ("in_app", "email")),
}

class _Safe(dict):
    def __missing__(self, key):
        return ""

def render(event, **vars):
    """Pure: returns (title, text, channels). Unknown events are a programming error."""
    if event not in EVENTS:
        raise ValueError(f"Unknown notification event: {event}")
    title, template, channels = EVENTS[event]
    return title, template.format_map(_Safe(vars)), channels

def title_for(event):
    return EVENTS[event][0] if event in EVENTS else str(event).replace(".", " ").replace("_", " ").capitalize()

def notify(cur, user_id, event, **vars):
    title, text, channels = render(event, **vars)
    for ch in channels:
        cur.execute("""INSERT INTO notifications(user_id,channel,event,body,sent_at)
                       VALUES(%s,%s,%s,%s, CASE WHEN %s = 'in_app' THEN now() END)""",
                    (str(user_id), ch, event, text, ch))
    return len(channels)

def send_email(to, subject, body):
    if os.getenv("NOTIFY_MODE", "log") != "smtp":
        log.info("email(stub) to=%s subject=%s body=%s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = os.environ.get("SMTP_FROM", os.environ["SMTP_USER"]), to, subject
    msg.set_content(body)
    with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.getenv("SMTP_PORT", "587")), timeout=20) as s:
        s.starttls()
        s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        s.send_message(msg)

def send_sms(to, body):
    log.info("sms(stub) to=%s body=%s", to, body)   # replace when an SMS provider is approved (FR-043)

def dispatch_pending(cur, limit=50, email_fn=send_email, sms_fn=send_sms):
    """Send queued email/sms rows. Failures are retried up to MAX_ATTEMPTS. Returns {'sent': n, 'failed': n}."""
    cur.execute("""SELECT n.id, n.channel, n.event, n.body, u.email, u.phone
                     FROM notifications n JOIN users u ON u.id = n.user_id
                    WHERE n.sent_at IS NULL AND n.channel IN ('email','sms') AND n.attempts < %s
                    ORDER BY n.id LIMIT %s FOR UPDATE OF n SKIP LOCKED""", (MAX_ATTEMPTS, limit))
    sent = failed = 0
    for r in cur.fetchall():
        try:
            if r["channel"] == "email":
                email_fn(r["email"], title_for(r["event"]), r["body"])
            else:
                sms_fn(r["phone"], r["body"])
            cur.execute("UPDATE notifications SET sent_at = now() WHERE id = %s", (r["id"],))
            sent += 1
        except Exception as e:   # one bad message must not stop the others
            cur.execute("UPDATE notifications SET attempts = attempts + 1, last_error = %s WHERE id = %s", (str(e)[:300], r["id"]))
            failed += 1
    return {"sent": sent, "failed": failed}
