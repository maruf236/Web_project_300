"""Trip and GPS database logic (UC-012, UC-013, UC-014). Owner: Sarwar (Week 6). Needs only a psycopg2 cursor.
Trip history is created automatically when a ride is started (FR-036). Browser closure never deletes a trip (FR-039):
points are stored one by one (duplicates ignored), and an open trip with no sign of life becomes Review Required (FR-040)."""
import os
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from . import notifier, trip_rules as tr

class TripError(Exception):
    """code: NOT_FOUND | BOOKING_NOT_CONFIRMED | TRIP_NOT_ACTIVE | BAD_POINT | BAD_TIME"""
    def __init__(self, code, message):
        super().__init__(message)
        self.code, self.message = code, message

_iso = lambda d: d.isoformat() if d else None
TRIP_SELECT = """SELECT t.id, t.booking_id, t.state, t.started_at, t.ended_at, t.actual_distance_km,
       b.fare_bdt, b.student_id, o.provider_id, o.origin_name, o.destination_name,
       (SELECT pa.state FROM payment_attempts pa WHERE pa.booking_id = b.id
         ORDER BY (pa.state = 'confirmed') DESC, pa.created_at DESC LIMIT 1) AS payment_state
  FROM trips t JOIN bookings b ON b.id = t.booking_id JOIN ride_offers o ON o.id = b.offer_id"""

def trip_json(r, uid):
    """Exactly the shape the frontend expects (docs/trips_complaints_api_contract.md)."""
    return {"id": str(r["id"]), "bookingId": str(r["booking_id"]), "state": r["state"], "startedAt": _iso(r["started_at"]),
            "endedAt": _iso(r["ended_at"]), "origin": r["origin_name"], "destination": r["destination_name"],
            "actualDistanceKm": None if r["actual_distance_km"] is None else str(r["actual_distance_km"]),
            "fareBdt": str(r["fare_bdt"]), "paymentState": r["payment_state"] or "none",
            "myRole": tr.role_of(uid, r["student_id"], r["provider_id"])}

def get_trip(cur, trip_id, uid):
    cur.execute(TRIP_SELECT + " WHERE t.id = %s", (str(trip_id),))
    r = cur.fetchone()
    if not r or tr.role_of(uid, r["student_id"], r["provider_id"]) is None:
        raise TripError("NOT_FOUND", "Trip not found")          # same answer for 'does not exist' and 'not yours' (SEC-005)
    return trip_json(r, uid)

def list_trips(cur, uid):
    cur.execute(TRIP_SELECT + " WHERE b.student_id = %s OR o.provider_id = %s ORDER BY t.started_at DESC NULLS LAST LIMIT 100", (str(uid), str(uid)))
    return [trip_json(r, uid) for r in cur.fetchall()]

def start_trip(cur, booking_id, uid, lon=None, lat=None):
    """Returns (trip_id, created). Calling it again for the same booking returns the same trip."""
    cur.execute("""SELECT b.id, b.state, b.student_id, o.provider_id, o.origin_name, o.destination_name
                     FROM bookings b JOIN ride_offers o ON o.id = b.offer_id WHERE b.id = %s FOR UPDATE OF b""", (str(booking_id),))
    b = cur.fetchone()
    if not b or tr.role_of(uid, b["student_id"], b["provider_id"]) is None:
        raise TripError("NOT_FOUND", "Booking not found")
    cur.execute("SELECT id FROM trips WHERE booking_id = %s", (str(booking_id),))
    existing = cur.fetchone()
    if existing:
        return existing["id"], False
    if not tr.can_start(b["state"]):
        raise TripError("BOOKING_NOT_CONFIRMED", "A ride can only be started from a confirmed booking.")
    pt = (float(lon), float(lat)) if tr.valid_point(lon, lat) else (None, None)     # start location only when available (FR-038)
    cur.execute("""INSERT INTO trips(booking_id, state, started_at, start_point)
                   VALUES(%s, 'in_progress', now(), ST_SetSRID(ST_MakePoint(%s::float8, %s::float8), 4326)) RETURNING id""", (str(booking_id), pt[0], pt[1]))
    tid = cur.fetchone()["id"]
    other = b["provider_id"] if str(uid) == str(b["student_id"]) else b["student_id"]
    notifier.notify(cur, other, "trip.started", origin=b["origin_name"], destination=b["destination_name"])
    return tid, True

def record_point(cur, trip_id, uid, lon, lat, recorded_at, now=None):
    """One GPS point. The same recorded_at for the same trip is stored once, so retries are harmless (FR-039)."""
    if not tr.valid_point(lon, lat):
        raise TripError("BAD_POINT", "The location is invalid or outside Bangladesh.")
    ok, why = tr.point_time_ok(recorded_at, now or datetime.now(timezone.utc))
    if not ok:
        raise TripError("BAD_TIME", why)
    cur.execute("""SELECT t.state, b.student_id, o.provider_id FROM trips t JOIN bookings b ON b.id = t.booking_id
                     JOIN ride_offers o ON o.id = b.offer_id WHERE t.id = %s""", (str(trip_id),))
    r = cur.fetchone()
    if not r or tr.role_of(uid, r["student_id"], r["provider_id"]) is None:
        raise TripError("NOT_FOUND", "Trip not found")
    if r["state"] != "in_progress":
        raise TripError("TRIP_NOT_ACTIVE", "This trip is no longer in progress.")
    cur.execute("""INSERT INTO gps_points(trip_id, geom, recorded_at, user_id)
                   VALUES(%s, ST_SetSRID(ST_MakePoint(%s::float8, %s::float8), 4326), %s, %s)
                   ON CONFLICT (trip_id, recorded_at) DO NOTHING""", (str(trip_id), float(lon), float(lat), recorded_at, str(uid)))

def _distance_km(cur, trip_id, provider_id):
    cur.execute("SELECT user_id, count(*) AS n FROM gps_points WHERE trip_id = %s AND user_id IS NOT NULL GROUP BY user_id", (str(trip_id),))
    who = tr.choose_track_user({str(r["user_id"]): r["n"] for r in cur.fetchall()}, provider_id)
    if not who:
        return None
    cur.execute("""SELECT ST_Length(ST_MakeLine(geom ORDER BY recorded_at)::geography) / 1000.0 AS km
                     FROM gps_points WHERE trip_id = %s AND user_id = %s""", (str(trip_id), who))
    km = cur.fetchone()["km"]
    return None if km is None else Decimal(str(km)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)

def end_trip(cur, trip_id, uid, lon=None, lat=None):
    """Either person confirms the end. Returns True when this call completed the trip, False if it was already complete."""
    cur.execute("""SELECT t.id, t.state, b.id AS booking_id, b.student_id, o.provider_id, o.origin_name, o.destination_name
                     FROM trips t JOIN bookings b ON b.id = t.booking_id JOIN ride_offers o ON o.id = b.offer_id
                    WHERE t.id = %s FOR UPDATE OF t""", (str(trip_id),))
    r = cur.fetchone()
    if not r or tr.role_of(uid, r["student_id"], r["provider_id"]) is None:
        raise TripError("NOT_FOUND", "Trip not found")
    if r["state"] == "completed":
        return False
    if not tr.can_end(r["state"]):
        raise TripError("TRIP_NOT_ACTIVE", "This trip cannot be ended.")
    pt = (float(lon), float(lat)) if tr.valid_point(lon, lat) else (None, None)
    cur.execute("""UPDATE trips SET state = 'completed', ended_at = now(),
                          end_point = ST_SetSRID(ST_MakePoint(%s::float8, %s::float8), 4326), actual_distance_km = %s
                    WHERE id = %s""", (pt[0], pt[1], _distance_km(cur, trip_id, r["provider_id"]), str(trip_id)))
    cur.execute("UPDATE bookings SET state = 'completed' WHERE id = %s AND state = 'confirmed'", (str(r["booking_id"]),))
    for person in (r["student_id"], r["provider_id"]):
        notifier.notify(cur, person, "trip.completed", origin=r["origin_name"], destination=r["destination_name"])
    return True

def mark_stale(cur, max_hours=None, now=None):
    """Move open trips with no end and no recent GPS point to Review Required. Returns how many were moved."""
    hours = max_hours or int(os.getenv("TRIP_MAX_HOURS", tr.STALE_DEFAULT_HOURS))
    now = now or datetime.now(timezone.utc)
    cur.execute("""SELECT t.id, t.started_at, (SELECT max(g.recorded_at) FROM gps_points g WHERE g.trip_id = t.id) AS last_at,
                          b.student_id, o.provider_id, o.origin_name, o.destination_name
                     FROM trips t JOIN bookings b ON b.id = t.booking_id JOIN ride_offers o ON o.id = b.offer_id
                    WHERE t.state = 'in_progress' ORDER BY t.started_at LIMIT 500""")
    moved = 0
    for r in cur.fetchall():
        if r["started_at"] and tr.is_stale("in_progress", r["started_at"], r["last_at"], now, hours):
            cur.execute("UPDATE trips SET state = 'review_required' WHERE id = %s AND state = 'in_progress'", (str(r["id"]),))
            if cur.rowcount:
                moved += 1
                for person in (r["student_id"], r["provider_id"]):
                    notifier.notify(cur, person, "trip.review_required", origin=r["origin_name"], destination=r["destination_name"])
    return moved
