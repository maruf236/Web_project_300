"""AT-11 (duplicate payment callback -> one payment) on a real database. SKIPS if PostgreSQL is not reachable.
Needs schema + migrations 004-008 and DATABASE_URL.  Run:  python -m unittest tests.test_payment_db -v"""
import importlib.util, os, pathlib, threading, unittest, uuid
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
def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).parent.parent / rel)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
pr, br = _load("payment_rules", "app/services/payment_rules.py"), _load("booking_rules", "app/services/booking_rules.py")
LINE = '{"type":"LineString","coordinates":[[90.37,23.74],[90.41,23.74]]}'

@unittest.skipUnless(psycopg2 and DSN, "psycopg2 / DATABASE_URL not available")
class PaymentDbTests(unittest.TestCase):
    def setUp(self):
        try:
            self.c = psycopg2.connect(DSN)
        except Exception as e:
            self.skipTest(f"database not reachable: {e}")
        self.cur = self.c.cursor(cursor_factory=RealDictCursor)
        self.provider, self.student = self._user(), self._user()
        self.cur.execute("""INSERT INTO ride_offers(provider_id,origin_name,destination_name,route_geom,route_length_km,departure_at,
                              seats_total,seats_available,base_fare_bdt,fare_bdt,state)
                            VALUES(%s,'A','B',ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),4,now()+interval '1 day',1,0,40,40,'full') RETURNING id""",
                         (self.provider, LINE))
        self.offer = self.cur.fetchone()["id"]
        self.cur.execute("""INSERT INTO bookings(offer_id,student_id,state,fare_bdt,hold_expires_at)
                            VALUES(%s,%s,'pending',40, now()+interval '10 minutes') RETURNING id""", (self.offer, self.student))
        self.booking = self.cur.fetchone()["id"]; self.c.commit()

    def _user(self):
        u = uuid.uuid4(); n = u.int % 10**8
        self.cur.execute("INSERT INTO users(id,category,full_name,email,phone,password_hash) VALUES(%s,'student','T',%s,%s,'x')",
                         (str(u), f"pay-{u}@test.local", f"+88017{n:08d}")); return str(u)

    def _attempt(self):
        self.cur.execute("INSERT INTO payment_attempts(booking_id,attempt_key,amount_bdt) VALUES(%s,%s,40) RETURNING id", (self.booking, "RV-" + uuid.uuid4().hex[:20]))
        aid = self.cur.fetchone()["id"]; self.c.commit(); return aid

    def tearDown(self):
        if not hasattr(self, "c"): return
        self.c.rollback()
        self.cur.execute("DELETE FROM notifications WHERE user_id = ANY(%s::uuid[])", ([self.provider, self.student],))
        self.cur.execute("DELETE FROM payment_attempts WHERE booking_id=%s", (self.booking,))
        self.cur.execute("DELETE FROM bookings WHERE id=%s", (self.booking,))
        self.cur.execute("DELETE FROM ride_offers WHERE id=%s", (self.offer,))
        self.cur.execute("DELETE FROM users WHERE id = ANY(%s::uuid[])", ([self.provider, self.student],)); self.c.commit(); self.c.close()

    def apply(self, aid, decision="confirm", trx="TRX1"):
        conn = psycopg2.connect(DSN)
        try:
            out = pr.apply_outcome(conn.cursor(cursor_factory=RealDictCursor), aid, decision, trx, br.confirm_booking); conn.commit(); return out["result"]
        finally:
            conn.close()

    def state(self, sql, *p):
        self.cur.execute(sql, p); return self.cur.fetchone()

    def test_at11_ten_simultaneous_callbacks_make_one_payment(self):
        aid, results, barrier = self._attempt(), [], threading.Barrier(10)
        def go():
            barrier.wait(); results.append(self.apply(aid))
        ts = [threading.Thread(target=go) for _ in range(10)]; [t.start() for t in ts]; [t.join(30) for t in ts]
        self.assertEqual(sorted(results), ["already"] * 9 + ["confirmed"])
        self.assertEqual(self.state("SELECT count(*) AS n FROM payment_attempts WHERE booking_id=%s AND state='confirmed'", self.booking)["n"], 1)
        self.assertEqual(self.state("SELECT state FROM bookings WHERE id=%s", self.booking)["state"], "confirmed")

    def test_second_paid_attempt_is_flagged_for_refund(self):
        a1, a2 = self._attempt(), self._attempt()
        self.assertEqual(self.apply(a1), "confirmed"); self.assertEqual(self.apply(a2, trx="TRX2"), "double_paid")
        r = self.state("SELECT state, needs_refund FROM payment_attempts WHERE id=%s", a2)
        self.assertEqual((r["state"], r["needs_refund"]), ("failed", True))

    def test_payment_after_the_booking_was_cancelled_is_flagged_for_refund(self):
        aid = self._attempt(); self.cur.execute("UPDATE bookings SET state='cancelled' WHERE id=%s", (self.booking,)); self.c.commit()
        self.assertEqual(self.apply(aid), "confirmed_no_booking")
        self.assertTrue(self.state("SELECT needs_refund FROM payment_attempts WHERE id=%s", aid)["needs_refund"])

    def test_failed_payment_leaves_the_booking_pending(self):
        aid = self._attempt()
        self.assertEqual(self.apply(aid, "fail", None), "failed")
        self.assertEqual(self.state("SELECT state FROM bookings WHERE id=%s", self.booking)["state"], "pending")
        self.assertEqual(self.apply(aid, "confirm"), "already")       # a failed attempt cannot be confirmed later

if __name__ == "__main__":
    unittest.main()
