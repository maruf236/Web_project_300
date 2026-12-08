"""Trips, GPS, complaints, no-shows and suspension on a real database. Owner: Sarwar (Weeks 6-7). AT-13, AT-14, AT-16, AT-17, AT-18.
SKIPS if PostgreSQL or the app settings are missing. Needs schema + migrations 004-009 and DATABASE_URL.
Run:  python -m unittest tests.test_trips_cases_db -v"""
import json, os, unittest, uuid
from datetime import datetime, timedelta, timezone
try:
    from dotenv import load_dotenv; load_dotenv()
except Exception:
    pass
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except Exception:
    psycopg2 = None
DSN = os.getenv("DATABASE_URL")
try:
    from app.services import case_service as cases, trip_service as trips
    SVC_OK = True
except Exception:
    SVC_OK = False
LINE = '{"type":"LineString","coordinates":[[90.37,23.74],[90.41,23.74]]}'

@unittest.skipUnless(psycopg2 and DSN and SVC_OK, "psycopg2, DATABASE_URL or the app settings are not available")
class TripCaseDbTests(unittest.TestCase):
    def setUp(self):
        try:
            self.c = psycopg2.connect(DSN)
        except Exception as e:
            self.skipTest(f"database not reachable: {e}")
        self.cur = self.c.cursor(cursor_factory=RealDictCursor)
        self.users, self.offers = [], []
        self.provider, self.student, self.officer = self.user(), self.user(), self.user()

    def user(self):
        u = uuid.uuid4(); n = u.int % 10**8
        self.cur.execute("INSERT INTO users(id,category,full_name,email,phone,password_hash) VALUES(%s,'student','Test User',%s,%s,'x')", (str(u), f"tc-{u}@test.local", f"+88017{n:08d}"))
        self.users.append(str(u)); return str(u)

    def booking(self, state="confirmed", departed_hours_ago=2):
        self.cur.execute("""INSERT INTO ride_offers(provider_id, origin_name, destination_name, route_geom, route_length_km, departure_at, seats_total, seats_available,
                              base_fare_bdt, fare_bdt, state) VALUES(%s,'A','B',ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),4, now() - make_interval(hours => %s),1,0,40,40,'full') RETURNING id""",
                         (self.provider, LINE, departed_hours_ago))
        oid = str(self.cur.fetchone()["id"]); self.offers.append(oid)
        self.cur.execute("INSERT INTO bookings(offer_id, student_id, state, fare_bdt, cancelled_at) VALUES(%s,%s,%s,40, CASE WHEN %s = 'cancelled' THEN now() END) RETURNING id", (oid, self.student, state, state))
        return str(self.cur.fetchone()["id"])

    def tearDown(self):
        if not hasattr(self, "c"): return
        self.c.rollback(); u, o = self.users, self.offers
        for sql in ("DELETE FROM no_shows WHERE booking_id IN (SELECT id FROM bookings WHERE offer_id = ANY(%s::uuid[]))",
                    "DELETE FROM trips WHERE booking_id IN (SELECT id FROM bookings WHERE offer_id = ANY(%s::uuid[]))",
                    "DELETE FROM bookings WHERE offer_id = ANY(%s::uuid[])", "DELETE FROM ride_offers WHERE id = ANY(%s::uuid[])"):
            self.cur.execute(sql, (o,))
        for sql in ("DELETE FROM complaints WHERE reporter_id = ANY(%s::uuid[])", "DELETE FROM notifications WHERE user_id = ANY(%s::uuid[])", "DELETE FROM users WHERE id = ANY(%s::uuid[])"):
            self.cur.execute(sql, (u,))
        self.c.commit(); self.c.close()

    def point(self, i): return (90.37 + 0.002 * i, 23.74, datetime.now(timezone.utc) - timedelta(minutes=30 - i))
    def one(self, sql, *p): self.cur.execute(sql, p); return self.cur.fetchone()

    # ---------------- Week 6: trips and GPS ----------------
    def test_at13_trip_flow_from_start_to_end(self):
        bid = self.booking()
        tid, created = trips.start_trip(self.cur, bid, self.student, 90.37, 23.74); self.assertTrue(created)
        tid2, created2 = trips.start_trip(self.cur, bid, self.provider); self.assertEqual((tid2, created2), (tid, False))      # idempotent
        for i in range(3): trips.record_point(self.cur, tid, self.provider, *self.point(i))
        lon, lat, when = self.point(1); trips.record_point(self.cur, tid, self.provider, lon, lat, when)                      # duplicate time: ignored
        self.assertEqual(self.one("SELECT count(*) AS n FROM gps_points WHERE trip_id=%s", tid)["n"], 3)
        self.assertTrue(trips.end_trip(self.cur, tid, self.student, 90.376, 23.74))
        t = trips.get_trip(self.cur, tid, self.student)
        self.assertEqual((t["state"], t["myRole"]), ("completed", "student")); self.assertIsNotNone(t["actualDistanceKm"]); self.assertEqual(t["fareBdt"], "40.00")
        self.assertEqual(self.one("SELECT state FROM bookings WHERE id=%s", bid)["state"], "completed")
        self.assertFalse(trips.end_trip(self.cur, tid, self.provider))                                                          # ending twice is harmless
        with self.assertRaises(trips.TripError) as e: trips.record_point(self.cur, tid, self.provider, *self.point(5))
        self.assertEqual(e.exception.code, "TRIP_NOT_ACTIVE")
        with self.assertRaises(trips.TripError) as e: trips.get_trip(self.cur, tid, self.officer)                              # a stranger sees nothing
        self.assertEqual(e.exception.code, "NOT_FOUND")

    def test_a_trip_needs_a_confirmed_booking(self):
        with self.assertRaises(trips.TripError) as e: trips.start_trip(self.cur, self.booking("pending"), self.student)
        self.assertEqual(e.exception.code, "BOOKING_NOT_CONFIRMED")

    def test_at14_forgotten_trip_goes_to_review_and_a_late_end_completes_it(self):
        tid, _ = trips.start_trip(self.cur, self.booking(), self.student)
        self.cur.execute("UPDATE trips SET started_at = now() - interval '20 hours' WHERE id=%s", (tid,))
        self.assertGreaterEqual(trips.mark_stale(self.cur), 1)
        self.assertEqual(trips.get_trip(self.cur, tid, self.student)["state"], "review_required")
        self.assertTrue(trips.end_trip(self.cur, tid, self.provider))
        self.assertEqual(trips.get_trip(self.cur, tid, self.student)["state"], "completed")

    # ---------------- Week 7: complaints, no-shows, suspension ----------------
    def reported(self):
        """A reported no-show that the other person already answered, ready for an officer."""
        nid = cases.create_no_show(self.cur, self.student, self.booking(), "Waited twenty minutes at the gate.")
        cases.respond(self.cur, nid, self.provider, "My bike broke down on the way.")
        return nid

    def test_at16_a_cancelled_booking_cannot_be_reported(self):
        with self.assertRaises(cases.CaseError) as e: cases.create_no_show(self.cur, self.student, self.booking("cancelled"), "I did wait there.")
        self.assertEqual(e.exception.code, "CANCELLED_BOOKING")

    def test_an_accusation_alone_cannot_be_decided(self):
        nid = cases.create_no_show(self.cur, self.student, self.booking(), "Waited twenty minutes at the gate.")
        with self.assertRaises(cases.CaseError) as e: cases.decide_no_show(self.cur, nid, self.officer, "confirmed", "no response yet")
        self.assertEqual(e.exception.code, "NOT_ALLOWED")

    def test_at17_three_confirmed_no_shows_suspend_and_an_appeal_can_lift_it(self):
        ids = [self.reported() for _ in range(3)]
        for i in ids[:2]: cases.decide_no_show(self.cur, i, self.officer, "confirmed", "Evidence is clear")
        self.assertIsNone(self.one("SELECT suspended_until FROM users WHERE id=%s", self.provider)["suspended_until"])         # two are not enough
        last = cases.decide_no_show(self.cur, ids[2], self.officer, "confirmed", "Evidence is clear")
        self.assertTrue(last.get("suspended"))
        u = self.one("SELECT suspended_until > now() AS active, suspension_reason FROM users WHERE id=%s", self.provider)
        self.assertEqual((u["active"], u["suspension_reason"]), (True, "no_show"))
        cases.appeal(self.cur, ids[2], self.provider, "I was there, the passenger left early.")
        res = cases.decide_no_show(self.cur, ids[2], self.officer, "dismissed", "Appeal accepted")
        self.assertTrue(res.get("reactivated"))
        self.assertIsNone(self.one("SELECT suspended_until FROM users WHERE id=%s", self.provider)["suspended_until"])
        self.assertEqual(self.one("SELECT count(*) AS n FROM no_shows WHERE accused_id=%s AND suspension_applied_at IS NOT NULL", self.provider)["n"], 0)   # the other two count again

    def test_the_reporter_and_the_reported_cannot_decide_their_own_case(self):
        nid = self.reported()
        for who in (self.student, self.provider):
            with self.assertRaises(cases.CaseError) as e: cases.decide_no_show(self.cur, nid, who, "dismissed", "my own case")
            self.assertEqual(e.exception.code, "FORBIDDEN")

    def test_at18_complaint_decision_is_stored_and_visible_to_the_reporter(self):
        c = cases.create_complaint(self.cur, self.student, None, "behaviour", "The rider was rude to me.")
        cases.decide_complaint(self.cur, c["id"], self.officer, "resolved", "Warning sent to the rider.")
        mine = cases.list_complaints(self.cur, self.student)
        self.assertEqual((mine[0]["status"], mine[0]["outcome"]), ("resolved", "Warning sent to the rider."))
        with self.assertRaises(cases.CaseError): cases.decide_complaint(self.cur, c["id"], self.officer, "dismissed", "second decision")

if __name__ == "__main__":
    unittest.main()
