"""Week 7 (Ali): edge cases for AT-05..AT-08 on the matching rules. No database needed.
The same cases run against the real PostGIS SQL in test_spatial_db.py."""
import importlib.util, pathlib, unittest
_spec = importlib.util.spec_from_file_location("matching", pathlib.Path(__file__).parent.parent / "app/services/matching.py")
m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(m)
O, P = (90.37, 23.74), (90.38, 23.75)
road = lambda metres: (lambda a, b: metres)
def boom(a, b): raise m.RoutingError("down")

class AT06RoadDistance(unittest.TestCase):
    def test_table(self):
        for metres, visible in ((0, False), (500, False), (999, False), (1000, True), (1001, True), (25000, True)):
            with self.subTest(metres=metres):
                self.assertEqual(m.decide(True, 10000, 10000, O, P, road(metres)).visible, visible)

    def test_fractional_metres_below_one_km(self):
        self.assertFalse(m.decide(True, 10000, 10000, O, P, road(999.9)).visible)    # int() truncates, still below 1000

class AT07Containment(unittest.TestCase):
    def test_not_contained_is_always_rejected(self):
        for overlap in (0, 5000, 9999, 10000):
            with self.subTest(overlap=overlap):
                d = m.decide(False, overlap, 10000, O, P, road(5000))
                self.assertFalse(d.visible); self.assertEqual(d.reason, "not_contained")

class AT08EightyPercent(unittest.TestCase):
    def test_boundary_table(self):
        for overlap, visible in ((7999, False), (7999.9, False), (8000, True), (8000.1, True), (10000, True)):
            with self.subTest(overlap=overlap):
                self.assertEqual(m.decide(True, overlap, 10000, O, P, road(5000)).visible, visible)

    def test_different_route_lengths_use_the_same_percentage(self):
        for provider_m in (1234, 5000, 10000, 123456):
            self.assertTrue(m.decide(True, provider_m * 0.8, provider_m, O, P, road(5000)).visible, provider_m)
            self.assertFalse(m.decide(True, provider_m * 0.7999, provider_m, O, P, road(5000)).visible, provider_m)

class OrderOfChecks(unittest.TestCase):
    def test_cheap_checks_run_before_the_routing_call(self):
        calls = []
        def spy(a, b): calls.append(1); return 5000
        m.decide(False, 10000, 10000, O, P, spy); m.decide(True, 100, 10000, O, P, spy)
        self.assertEqual(calls, [])                  # no routing request for offers that cannot match anyway

    def test_routing_failure_never_falls_back_to_straight_line(self):
        d = m.decide(True, 10000, 10000, O, P, boom)
        self.assertEqual((d.visible, d.reason), (False, "routing_failed"))

if __name__ == "__main__":
    unittest.main()
