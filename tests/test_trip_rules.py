"""No database needed.  Run: python -m unittest discover -s tests -v   (FR-036..FR-041, AT-13, AT-14)"""
import importlib.util, pathlib, unittest
from datetime import datetime, timedelta, timezone
_spec = importlib.util.spec_from_file_location("trip_rules", pathlib.Path(__file__).parent.parent / "app/services/trip_rules.py")
tr = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(tr)
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)

class StartAndEndRules(unittest.TestCase):
    def test_at13_trip_starts_only_from_a_confirmed_booking(self):
        self.assertTrue(tr.can_start("confirmed"))
        for s in ("pending", "cancelled", "completed", None): self.assertFalse(tr.can_start(s), s)

    def test_a_late_end_confirmation_can_finish_a_review_required_trip(self):
        self.assertTrue(tr.can_end("in_progress")); self.assertTrue(tr.can_end("review_required"))
        self.assertFalse(tr.can_end("completed")); self.assertFalse(tr.can_end("cancelled"))

    def test_only_the_two_people_of_the_booking_have_a_role(self):
        self.assertEqual(tr.role_of("s1", "s1", "p1"), "student"); self.assertEqual(tr.role_of("p1", "s1", "p1"), "provider")
        self.assertIsNone(tr.role_of("x", "s1", "p1"))

class PointRules(unittest.TestCase):
    def test_points_must_be_inside_bangladesh(self):
        self.assertTrue(tr.valid_point(90.4, 23.7)); self.assertTrue(tr.valid_point("90.4", "23.7"))
        for lon, lat in ((77.2, 28.6), (90.4, 40), (None, 23), ("x", 1), (float("nan"), 23)): self.assertFalse(tr.valid_point(lon, lat), (lon, lat))

    def test_point_time_window(self):
        self.assertEqual(tr.point_time_ok(NOW - timedelta(seconds=30), NOW), (True, None))
        self.assertEqual(tr.point_time_ok(NOW + timedelta(minutes=4), NOW), (True, None))
        self.assertFalse(tr.point_time_ok(NOW + timedelta(minutes=6), NOW)[0])
        self.assertFalse(tr.point_time_ok(NOW - timedelta(hours=49), NOW)[0])
        self.assertTrue(tr.point_time_ok(NOW - timedelta(hours=47), NOW)[0])           # queued while offline, still accepted
        self.assertTrue(tr.point_time_ok(datetime(2026, 12, 1, 11, 59), NOW)[0])       # no time zone given: treated as UTC

class RecoveryRules(unittest.TestCase):
    def test_at14_browser_closed_trip_is_kept_until_nothing_is_heard_for_a_long_time(self):
        start = NOW - timedelta(hours=3)
        self.assertFalse(tr.is_stale("in_progress", start, None, NOW))                       # still within 12 hours
        self.assertTrue(tr.is_stale("in_progress", NOW - timedelta(hours=13), None, NOW))    # nothing for 13 hours -> review (FR-040)
        self.assertFalse(tr.is_stale("in_progress", NOW - timedelta(hours=13), NOW - timedelta(minutes=5), NOW))   # recent GPS point: alive
        for s in ("completed", "review_required", "cancelled"): self.assertFalse(tr.is_stale(s, NOW - timedelta(days=2), None, NOW))

    def test_the_route_comes_from_the_provider_phone_when_it_has_enough_points(self):
        self.assertEqual(tr.choose_track_user({"p": 5, "s": 50}, "p"), "p")
        self.assertEqual(tr.choose_track_user({"p": 1, "s": 4}, "p"), "s")
        self.assertIsNone(tr.choose_track_user({"p": 1, "s": 1}, "p")); self.assertIsNone(tr.choose_track_user({}, "p"))

if __name__ == "__main__":
    unittest.main()
