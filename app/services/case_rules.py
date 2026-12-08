"""Complaint, no-show and suspension decisions (FR-044..FR-051). Owner: Sarwar (Week 7). Pure functions: no Flask, no database."""
import os
from datetime import timedelta

NO_SHOW_LIMIT = 3                                            # FR-049: three confirmed no-shows -> two-month suspension
WINDOW_DAYS = int(os.getenv("NO_SHOW_WINDOW_DAYS", "90"))    # OR-05 is OPEN: PROPOSED rolling 90 days
RESPONSE_HOURS = 48                                          # PROPOSED (OR-06): time the other person has to respond
APPEAL_DAYS = 7                                              # PROPOSED (OR-06): time to appeal a confirmed no-show
COMPLAINT_KINDS = ("safety", "behaviour", "payment", "other")
COMPLAINT_DECISIONS = ("resolved", "dismissed")
NO_SHOW_DECISIONS = ("confirmed", "dismissed")

_REPORT_MESSAGES = {
    "CANCELLED_BOOKING": "A cancelled booking can never be reported as a no-show.",
    "NOT_CONFIRMED": "Only a confirmed booking can be reported as a no-show.",
    "TRIP_STARTED": "A trip was started for this booking, so it cannot be a no-show.",
    "TOO_EARLY": "A no-show can only be reported after the departure time.",
}
def report_message(code):
    return _REPORT_MESSAGES.get(code, "This booking cannot be reported.")

def can_report(booking_state, trip_exists, departure_at, now):
    """(ok, code). A cancellation is NEVER a no-show (FR-046). Somebody who started a trip did turn up."""
    if booking_state == "cancelled": return False, "CANCELLED_BOOKING"
    if booking_state != "confirmed": return False, "NOT_CONFIRMED"
    if trip_exists: return False, "TRIP_STARTED"
    if departure_at > now: return False, "TOO_EARLY"
    return True, None

def can_respond(status, role):
    return role == "accused" and status == "reported"

def can_appeal(status, role, decided_at, appealed_at, now):
    """Only the reported person, only once, only for a confirmed no-show, only within APPEAL_DAYS (FR-047)."""
    return (role == "accused" and status == "confirmed" and appealed_at is None and decided_at is not None
            and now - decided_at <= timedelta(days=APPEAL_DAYS))

def can_decide(status, created_at, now):
    """An officer decides after the response, after the response time ran out, or on an appeal. An accusation alone never counts (FR-048)."""
    if status in ("responded", "appealed"): return True
    return status == "reported" and now - created_at >= timedelta(hours=RESPONSE_HOURS)

def countable_ids(rows, now, window_days=None):
    """Confirmed no-shows that count toward a NEW suspension: inside the window and not already used for one."""
    days = WINDOW_DAYS if window_days is None else window_days
    return [r["id"] for r in rows if r["status"] == "confirmed" and r["suspension_applied_at"] is None
            and r["decided_at"] is not None and now - r["decided_at"] <= timedelta(days=days)]

def should_suspend(count):
    return count >= NO_SHOW_LIMIT
