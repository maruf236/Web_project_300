"""Week 7 (Ali): stress tests for seat reservation under heavy parallel use (AT-12).
Needs PostgreSQL with schema + migrations loaded and DATABASE_URL set. SKIPS otherwise.
Run:  python -m unittest tests.test_stress_db -v
Rule checked after every test: live bookings + free seats = 1 for every offer (a motorcycle has one passenger seat)."""
import importlib.util, json, pathlib, random, threading, unittest
from tests import dbhelpers as h

_spec = importlib.util.spec_from_file_location("booking_rules", pathlib.Path(__file__).parent.parent / "app/services/booking_rules.py")
br = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(br)
ROUTE = json.dumps(h.LINE)
EXPECTED = (br.SeatUnavailable, br.AlreadyBooked, br.BookingError)

def run_parallel(jobs):
    """Run callables at the same moment. Returns (results, unexpected_errors)."""
    barrier, results, errors = threading.Barrier(len(jobs)), [], []
    def worker(fn):
        barrier.wait()
        try: results.append(fn())
        except EXPECTED as e: results.append(type(e).__name__)
        except Exception as e: errors.append(repr(e))            # deadlocks and other surprises end up here
    ts = [threading.Thread(target=worker, args=(j,)) for j in jobs]
    [t.start() for t in ts]; [t.join(timeout=60) for t in ts]
    return results, errors

def in_tx(fn):
    conn = h.connect()
    try:
        cur = conn.cursor(cursor_factory=h.RealDictCursor); out = fn(cur); conn.commit(); return out
    except Exception:
        conn.rollback(); raise
    finally:
        conn.close()

@unittest.skipUnless(h.AVAILABLE, "psycopg2 / DATABASE_URL not available")
class StressTests(unittest.TestCase):
    def setUp(self):
        try: self.fx = h.Fx()
        except Exception as e: self.skipTest(f"database not reachable: {e}")

    def tearDown(self):
        if hasattr(self, "fx"): self.fx.close()

    def book(self, offer, student): return in_tx(lambda cur: br.reserve_seat(cur, offer, student, ROUTE, 10000, 5000)[0])

    def assert_invariants(self):
        cur = self.fx.cur
        for oid in self.fx.offers:
            cur.execute("SELECT seats_available, state FROM ride_offers WHERE id=%s", (oid,)); o = cur.fetchone()
            cur.execute("SELECT count(*) AS n FROM bookings WHERE offer_id=%s AND state IN ('pending','confirmed')", (oid,))
            live = cur.fetchone()["n"]
            self.assertEqual(live + o["seats_available"], 1, f"offer {oid}: {live} live + {o['seats_available']} free")
            if o["state"] != "cancelled": self.assertEqual(o["state"] == "full", o["seats_available"] == 0)

    def test_100_students_one_seat(self):
        _, oid = self.fx.provider(); students = [self.fx.user("s") for _ in range(100)]
        res, err = run_parallel([lambda s=s: self.book(oid, s) and "ok" for s in students])
        self.assertEqual(err, []); self.assertEqual(res.count("ok"), 1); self.assertEqual(res.count("SeatUnavailable"), 99)
        self.assert_invariants()

    def test_many_offers_many_students_no_overselling(self):
        offers = [self.fx.provider()[1] for _ in range(5)]; students = [self.fx.user("s") for _ in range(40)]
        jobs = [(lambda o=o, s=s: self.book(o, s) and "ok") for s in students for o in offers]; random.shuffle(jobs)
        res, err = run_parallel(jobs)
        self.assertEqual(err, []); self.assertEqual(res.count("ok"), 5)        # one booking per offer, no more
        self.assert_invariants()

    def test_cancel_and_new_bookings_at_the_same_time(self):
        _, oid = self.fx.provider(); first = self.fx.user("first"); self.book(oid, first)
        cur = self.fx.cur; cur.execute("SELECT id FROM bookings WHERE offer_id=%s", (oid,)); bid = cur.fetchone()["id"]
        rivals = [self.fx.user("s") for _ in range(20)]
        jobs = [lambda: in_tx(lambda c: br.cancel_booking(c, bid, first, "plans changed")) and "cancelled"] + [lambda s=s: self.book(oid, s) and "ok" for s in rivals]
        res, err = run_parallel(jobs)
        self.assertEqual(err, [], err); self.assertIn("cancelled", res); self.assertLessEqual(res.count("ok"), 1)
        self.assert_invariants()

    def test_hold_release_and_new_bookings_at_the_same_time(self):
        _, oid = self.fx.provider(); old = self.fx.user("old"); self.book(oid, old)
        self.fx.cur.execute("UPDATE bookings SET hold_expires_at = now() - interval '1 minute' WHERE offer_id=%s", (oid,)); self.fx.c.commit()
        rivals = [self.fx.user("s") for _ in range(20)]
        jobs = [lambda: in_tx(lambda c: br.release_expired_holds(c)) and "swept"] * 3 + [lambda s=s: self.book(oid, s) and "ok" for s in rivals]
        res, err = run_parallel(jobs)
        self.assertEqual(err, [], err); self.assertLessEqual(res.count("ok"), 1)
        self.assert_invariants()

    def test_double_cancel_race_gives_back_only_one_seat(self):
        _, oid = self.fx.provider(); s = self.fx.user("s"); self.book(oid, s)
        cur = self.fx.cur; cur.execute("SELECT id FROM bookings WHERE offer_id=%s", (oid,)); bid = cur.fetchone()["id"]
        res, err = run_parallel([lambda: in_tx(lambda c: br.cancel_booking(c, bid, s, "twice")) and "cancelled"] * 10)
        self.assertEqual(err, []); self.assertEqual(res.count("cancelled"), 1)
        self.assert_invariants()

if __name__ == "__main__":
    unittest.main()
