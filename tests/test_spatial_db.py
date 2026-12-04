"""Week 7 (Ali): runs the REAL PostGIS search SQL on test data (AT-05, AT-06, AT-07, AT-08).
Needs PostgreSQL with schema + migrations loaded and DATABASE_URL set. SKIPS otherwise.
Run:  python -m unittest tests.test_spatial_db -v"""
import json, unittest
from datetime import datetime, timedelta, timezone
from tests import dbhelpers as h

try:
    from app.routes import search as search_mod
    from app.services import matching
except Exception as e:                    # Flask or settings not available
    search_mod = None; _why = str(e)

@unittest.skipUnless(h.AVAILABLE and search_mod, "database or app settings not available")
class SpatialSqlTests(unittest.TestCase):
    def setUp(self):
        try:
            self.fx = h.Fx()
        except Exception as e:
            self.skipTest(f"database not reachable: {e}")
        self.student = self.fx.user("student")

    def tearDown(self):
        if hasattr(self, "fx"): self.fx.close()

    def rows(self, coords, hours_from=0, hours_to=48):
        now = datetime.now(timezone.utc)
        self.fx.cur.execute(search_mod.CANDIDATE_SQL, {"route": json.dumps({"type": "LineString", "coordinates": coords}),
            "tol": matching.CORRIDOR_TOLERANCE_M, "me": self.student, "a": now + timedelta(hours=hours_from),
            "b": now + timedelta(hours=hours_to), "lim": 200})
        mine = set(self.fx.offers)
        return [r for r in self.fx.cur.fetchall() if str(r["id"]) in mine]

    def bps(self, r): return matching.provider_match_bps(float(r["overlap_m"]), float(r["provider_m"]))

    def test_at05_service_off_is_not_visible(self):
        self.fx.provider(service_on=False)
        self.assertEqual(self.rows([h.point(0), h.point(1)]), [])

    def test_service_on_is_visible(self):
        self.fx.provider(service_on=True)
        self.assertEqual(len(self.rows([h.point(0), h.point(1)])), 1)

    def test_at07_route_leaving_the_provider_route_is_not_contained(self):
        self.fx.provider()
        off_road = [h.point(.25), h.point(.5), [h.point(.5)[0], h.point(.5)[1] + 0.01]]          # B-C-X
        r = self.rows(off_road); self.assertEqual(len(r), 1); self.assertFalse(r[0]["covered"])

    def test_sub_route_is_contained_but_below_80_percent(self):
        self.fx.provider(); r = self.rows([h.point(.25), h.point(.5)])
        self.assertTrue(r[0]["covered"]); self.assertLess(self.bps(r[0]), matching.MATCH_MIN_BPS)

    def test_full_route_is_100_percent(self):
        self.fx.provider(); r = self.rows([h.point(0), h.point(1)])
        self.assertTrue(r[0]["covered"]); self.assertGreaterEqual(self.bps(r[0]), 9990)

    def test_at08_85_percent_passes_75_percent_fails(self):
        self.fx.provider()
        self.assertGreaterEqual(self.bps(self.rows([h.point(0), h.point(.85)])[0]), matching.MATCH_MIN_BPS)
        self.assertLess(self.bps(self.rows([h.point(0), h.point(.75)])[0]), matching.MATCH_MIN_BPS)

    def test_at06_road_distance_boundary_with_real_candidate(self):
        self.fx.provider(); r = self.rows([h.point(0), h.point(1)])[0]
        for metres, visible in ((999, False), (1000, True)):
            d = matching.decide(bool(r["covered"]), float(r["overlap_m"]), float(r["provider_m"]), (0, 0), (0, 0), lambda a, b, m=metres: m)
            self.assertEqual(d.visible, visible, metres)

    def test_offer_outside_the_time_window_is_not_returned(self):
        self.fx.provider(hours=24)
        self.assertEqual(self.rows([h.point(0), h.point(1)], hours_from=0, hours_to=2), [])

    def test_unverified_provider_is_not_returned(self):
        self.fx.provider(identity="pending"); self.assertEqual(self.rows([h.point(0), h.point(1)]), [])
        self.fx.provider(rider="pending"); self.assertEqual(self.rows([h.point(0), h.point(1)]), [])

if __name__ == "__main__":
    unittest.main()
