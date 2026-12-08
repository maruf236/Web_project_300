"""Trip and GPS decisions (FR-036..FR-041). Owner: Sarwar (Week 6). Pure functions: no Flask, no database."""
import math
from datetime import datetime, timedelta, timezone

BD_BOX = (88.0, 93.0, 20.5, 26.7)          # min lon, max lon, min lat, max lat (same box the offer API uses)
MAX_FUTURE = timedelta(minutes=5)           # a point cannot come from the future (clock differences allowed)
MAX_AGE = timedelta(hours=48)               # points waiting offline longer than this are not accepted
STALE_DEFAULT_HOURS = 12                    # PROPOSED (the SRS has no number): no sign of life for 12 h -> Review Required

def role_of(user_id, student_id, provider_id):
    u = str(user_id)
    return "student" if u == str(student_id) else "provider" if u == str(provider_id) else None

def valid_point(lon, lat):
    try:
        lon, lat = float(lon), float(lat)
    except (TypeError, ValueError):
        return False
    return all(map(math.isfinite, (lon, lat))) and BD_BOX[0] <= lon <= BD_BOX[1] and BD_BOX[2] <= lat <= BD_BOX[3]

def point_time_ok(recorded_at, now):
    """Returns (ok, reason)."""
    t = recorded_at if recorded_at.tzinfo else recorded_at.replace(tzinfo=timezone.utc)
    if t > now + MAX_FUTURE:
        return False, "The time of this location is in the future."
    if t < now - MAX_AGE:
        return False, "This location is too old to accept."
    return True, None

def can_start(booking_state):
    """A trip starts only from a confirmed (paid) booking. GPS alone never creates or proves a trip (FR-036, FR-037)."""
    return booking_state == "confirmed"

def can_end(trip_state):
    """A late end confirmation can still finish a trip that was moved to Review Required."""
    return trip_state in ("in_progress", "review_required")

def is_stale(state, started_at, last_point_at, now, max_hours=STALE_DEFAULT_HOURS):
    """FR-040: an open trip with no end confirmation and no sign of life moves to Review Required."""
    if state != "in_progress":
        return False
    last = max(t for t in (started_at, last_point_at) if t is not None)
    return now - last >= timedelta(hours=max_hours)

def choose_track_user(counts_by_user, provider_id):
    """Both phones may send points. The route is the PROVIDER's phone (the motorcycle) when it sent at least 2 points,
    otherwise the other phone if it did. Returns a user id or None (no distance is stored then, FR-038 'when available')."""
    if counts_by_user.get(str(provider_id), 0) >= 2:
        return str(provider_id)
    best = max(counts_by_user.items(), key=lambda kv: kv[1], default=(None, 0))
    return best[0] if best[1] >= 2 else None
