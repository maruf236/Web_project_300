"""Trips and GPS (UC-012..UC-014). Owner: Sarwar (Week 6). Matches docs/trips_complaints_api_contract.md and the
frontend screens in frontend/src/features/trips. A person sees only their own trips (FR-041, SEC-005)."""
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID
from flask import Blueprint, jsonify, request, g
from pydantic import BaseModel
from ..db import tx, audit
from ..errors import HttpError
from ..security import require_auth, require_contact_verified
from ..services import trip_service as svc

bp = Blueprint("trips", __name__)
_STATUS = {"NOT_FOUND": 404, "BAD_POINT": 400, "BAD_TIME": 400}      # everything else is 409

def _fail(e):
    return HttpError(_STATUS.get(e.code, 409), e.message, e.code)

class StartIn(BaseModel):
    booking_id: UUID
    lon: Optional[float] = None       # optional: a blocked or missing GPS must never stop a ride from starting (FR-038)
    lat: Optional[float] = None

class EndIn(BaseModel):
    lon: Optional[float] = None
    lat: Optional[float] = None

class PointIn(BaseModel):
    lon: float
    lat: float
    recorded_at: datetime             # the phone's GPS time: sending the same point again is harmless

@bp.post("/start")
@require_auth
@require_contact_verified
def start():
    d = StartIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            tid, created = svc.start_trip(cur, d.booking_id, g.user["id"], d.lon, d.lat)
            if created:
                audit(cur, g.user["id"], "trip.start", "trip", tid)
            trip = svc.get_trip(cur, tid, g.user["id"])
    except svc.TripError as e:
        raise _fail(e)
    return jsonify(trip), (201 if created else 200)

@bp.get("/mine")
@require_auth
def mine():
    with tx() as cur:
        svc.mark_stale(cur)                          # keeps Review Required up to date without waiting for the job
        return jsonify(svc.list_trips(cur, g.user["id"]))

@bp.get("/<uuid:trip_id>")
@require_auth
def one(trip_id):
    try:
        with tx() as cur:
            svc.mark_stale(cur)
            return jsonify(svc.get_trip(cur, trip_id, g.user["id"]))
    except svc.TripError as e:
        raise _fail(e)

@bp.post("/<uuid:trip_id>/location")
@require_auth
@require_contact_verified
def location(trip_id):
    d = PointIn.model_validate(request.get_json(silent=True) or {})
    when = d.recorded_at if d.recorded_at.tzinfo else d.recorded_at.replace(tzinfo=timezone.utc)
    try:
        with tx() as cur:
            svc.record_point(cur, trip_id, g.user["id"], d.lon, d.lat, when)
    except svc.TripError as e:
        raise _fail(e)
    return jsonify(ok=True)

@bp.post("/<uuid:trip_id>/end")
@require_auth
@require_contact_verified
def end(trip_id):
    d = EndIn.model_validate(request.get_json(silent=True) or {})
    try:
        with tx() as cur:
            if svc.end_trip(cur, trip_id, g.user["id"], d.lon, d.lat):
                audit(cur, g.user["id"], "trip.end", "trip", trip_id)
            trip = svc.get_trip(cur, trip_id, g.user["id"])
    except svc.TripError as e:
        raise _fail(e)
    return jsonify(trip)
