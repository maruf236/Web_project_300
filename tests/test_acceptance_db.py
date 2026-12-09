"""Acceptance tests that call the REAL API (Flask test client) on a real database. Owner: Tamim (Week 7).
AT-02, AT-03, AT-04, AT-15 and the suspended-account answer the frontend relies on. SKIPS if PostgreSQL or the app settings are missing.
Needs schema + migrations 004-009 and DATABASE_URL.   Run:  python -m unittest tests.test_acceptance_db -v"""
import json, os, unittest, uuid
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
    from app import create_app
    from app.security import sign_token
    from app.services import verification_db as vdb
    APP_OK = True
except Exception:
    APP_OK = False
LINE = '{"type":"LineString","coordinates":[[90.37,23.74],[90.41,23.74]]}'

@unittest.skipUnless(psycopg2 and DSN and APP_OK, "psycopg2, DATABASE_URL or the app settings are not available")
class AcceptanceDbTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()

    def setUp(self):
        try:
            self.c = psycopg2.connect(DSN)
        except Exception as e:
            self.skipTest(f"database not reachable: {e}")
        self.cur = self.c.cursor(cursor_factory=RealDictCursor)
        self.users, self.offers = [], []
        self.client = self.app.test_client()

    def tearDown(self):
        if not hasattr(self, "c"): return
        self.c.rollback()
        self.cur.execute("DELETE FROM trips WHERE booking_id IN (SELECT id FROM bookings WHERE offer_id = ANY(%s::uuid[]))", (self.offers,))
        self.cur.execute("DELETE FROM bookings WHERE offer_id = ANY(%s::uuid[])", (self.offers,))
        self.cur.execute("DELETE FROM ride_offers WHERE id = ANY(%s::uuid[])", (self.offers,))
        self.cur.execute("DELETE FROM notifications WHERE user_id = ANY(%s::uuid[])", (self.users,))
        self.cur.execute("DELETE FROM users WHERE id = ANY(%s::uuid[])", (self.users,))
        self.c.commit(); self.c.close()

    def user(self, category="student", identity="verified", suspended=False):
        u = uuid.uuid4(); n = u.int % 10**8
        self.cur.execute("""INSERT INTO users(id, category, full_name, email, phone, password_hash, email_verified_at, phone_verified_at, identity_status, suspended_until)
                            VALUES(%s,%s,'Test User',%s,%s,'x', now(), now(), %s, CASE WHEN %s THEN now() + interval '1 day' END)""",
                         (str(u), category, f"acc-{u}@test.local", f"+88017{n:08d}", identity, suspended))
        self.c.commit(); self.users.append(str(u)); return str(u)

    def auth(self, uid): return {"Authorization": "Bearer " + sign_token(uid)}

    def booking(self, provider, student):
        self.cur.execute("""INSERT INTO ride_offers(provider_id, origin_name, destination_name, route_geom, route_length_km, departure_at, seats_total, seats_available,
                              base_fare_bdt, fare_bdt, state) VALUES(%s,'A','B',ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),4,now()+interval '1 day',1,0,40,40,'full') RETURNING id""", (provider, LINE))
        oid = str(self.cur.fetchone()["id"]); self.offers.append(oid)
        self.cur.execute("INSERT INTO bookings(offer_id, student_id, state, fare_bdt) VALUES(%s,%s,'confirmed',40) RETURNING id", (oid, student))
        bid = str(self.cur.fetchone()["id"]); self.c.commit(); return bid

    def test_at02_professional_cannot_use_passenger_endpoints(self):
        pro = self.user("professional")
        for method, path in (("post", "/api/rides/search"), ("post", "/api/bookings"), ("post", "/api/bookings/preview"), ("post", "/api/payments/bkash/create")):
            r = getattr(self.client, method)(path, json={}, headers=self.auth(pro))
            self.assertEqual(r.status_code, 403, path)

    def test_at03_unapproved_provider_cannot_publish(self):
        student = self.user("student")                       # verified identity, no rider approval
        r = self.client.post("/api/offers", json={}, headers=self.auth(student))
        self.assertEqual(r.status_code, 403); self.assertEqual(r.get_json()["code"], "PROVIDER_NOT_APPROVED")

    def test_at04_missing_student_email_blocks_identity_approval(self):
        uid = self.user("student", identity="pending")
        self.cur.execute("INSERT INTO student_profiles(user_id) VALUES(%s)", (uid,))
        for t in ("nid", "student_id", "enrolment"):
            self.cur.execute("INSERT INTO verification_documents(user_id, doc_type, storage_key, status) VALUES(%s,%s,'x','verified')", (uid, t))
        vdb.recompute(self.cur, uid); self.cur.execute("SELECT identity_status FROM users WHERE id=%s", (uid,))
        self.assertEqual(self.cur.fetchone()["identity_status"], "pending")                 # documents ok, email NOT confirmed
        self.cur.execute("UPDATE student_profiles SET institution_email_verified_at = now() WHERE user_id=%s", (uid,))
        vdb.recompute(self.cur, uid); self.cur.execute("SELECT identity_status FROM users WHERE id=%s", (uid,))
        self.assertEqual(self.cur.fetchone()["identity_status"], "verified")

    def test_at15_unrelated_booking_access_is_denied(self):
        provider, student, stranger = self.user("professional"), self.user("student"), self.user("student")
        bid = self.booking(provider, student)
        self.assertEqual(self.client.get(f"/api/bookings/{bid}", headers=self.auth(student)).status_code, 200)
        self.assertEqual(self.client.get(f"/api/bookings/{bid}", headers=self.auth(provider)).status_code, 200)
        self.assertEqual(self.client.get(f"/api/bookings/{bid}", headers=self.auth(stranger)).status_code, 403)
        self.cur.execute("INSERT INTO trips(booking_id, state, started_at) VALUES(%s,'in_progress',now()) RETURNING id", (bid,))
        tid = str(self.cur.fetchone()["id"]); self.c.commit()
        self.assertEqual(self.client.get(f"/api/trips/{tid}", headers=self.auth(stranger)).status_code, 404)
        self.assertEqual(self.client.get(f"/api/trips/{tid}", headers=self.auth(student)).status_code, 200)

    def test_a_suspended_account_gets_403_suspended_on_every_call(self):
        uid = self.user("student", suspended=True)            # the frontend turns this answer into the red banner
        r = self.client.get("/api/auth/me", headers=self.auth(uid))
        self.assertEqual((r.status_code, r.get_json()["code"]), (403, "SUSPENDED"))

if __name__ == "__main__":
    unittest.main()
