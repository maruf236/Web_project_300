"""No database needed.  Run: python -m unittest discover -s tests -v   (FR-046..FR-051, AT-16, AT-17)"""
import importlib.util, pathlib, unittest
from datetime import datetime, timedelta, timezone
_spec = importlib.util.spec_from_file_location("case_rules", pathlib.Path(__file__).parent.parent / "app/services/case_rules.py")
cr = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(cr)
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)
ago = lambda **kw: NOW - timedelta(**kw)

class ReportRules(unittest.TestCase):
    def test_at16_a_cancellation_is_never_a_no_show(self):
        self.assertEqual(cr.can_report("cancelled", False, ago(hours=2), NOW), (False, "CANCELLED_BOOKING"))

    def test_only_a_confirmed_booking_after_departure_with_no_trip(self):
        self.assertEqual(cr.can_report("confirmed", False, ago(hours=1), NOW), (True, None))
        self.assertEqual(cr.can_report("pending", False, ago(hours=1), NOW), (False, "NOT_CONFIRMED"))
        self.assertEqual(cr.can_report("completed", False, ago(hours=1), NOW), (False, "NOT_CONFIRMED"))
        self.assertEqual(cr.can_report("confirmed", True, ago(hours=1), NOW), (False, "TRIP_STARTED"))
        self.assertEqual(cr.can_report("confirmed", False, NOW + timedelta(hours=1), NOW), (False, "TOO_EARLY"))

    def test_every_refusal_has_a_message(self):
        for code in ("CANCELLED_BOOKING", "NOT_CONFIRMED", "TRIP_STARTED", "TOO_EARLY"): self.assertNotEqual(cr.report_message(code), cr.report_message("zzz"))

class ProcessRules(unittest.TestCase):
    def test_only_the_reported_person_can_respond_once(self):
        self.assertTrue(cr.can_respond("reported", "accused"))
        self.assertFalse(cr.can_respond("reported", "reporter")); self.assertFalse(cr.can_respond("responded", "accused"))

    def test_appeal_only_by_the_reported_person_once_within_seven_days(self):
        self.assertTrue(cr.can_appeal("confirmed", "accused", ago(days=3), None, NOW))
        self.assertFalse(cr.can_appeal("confirmed", "accused", ago(days=8), None, NOW))
        self.assertFalse(cr.can_appeal("confirmed", "accused", ago(days=1), ago(hours=5), NOW))      # already appealed
        self.assertFalse(cr.can_appeal("confirmed", "reporter", ago(days=1), None, NOW))
        for s in ("dismissed", "reported", "responded", "appealed"): self.assertFalse(cr.can_appeal(s, "accused", ago(days=1), None, NOW), s)

    def test_fr048_an_accusation_alone_is_not_decided_early(self):
        self.assertFalse(cr.can_decide("reported", ago(hours=47), NOW))              # still waiting for the response
        self.assertTrue(cr.can_decide("reported", ago(hours=48), NOW))               # response time ran out
        self.assertTrue(cr.can_decide("responded", ago(hours=1), NOW)); self.assertTrue(cr.can_decide("appealed", ago(hours=1), NOW))
        for s in ("confirmed", "dismissed"): self.assertFalse(cr.can_decide(s, ago(days=9), NOW))

class SuspensionRules(unittest.TestCase):
    row = lambda self, i, days, status="confirmed", used=None: {"id": i, "status": status, "decided_at": ago(days=days), "suspension_applied_at": used}

    def test_at17_three_confirmed_no_shows_suspend(self):
        rows = [self.row(1, 10), self.row(2, 20), self.row(3, 30)]
        self.assertTrue(cr.should_suspend(len(cr.countable_ids(rows, NOW)))); self.assertEqual(cr.NO_SHOW_LIMIT, 3)

    def test_two_are_not_enough(self):
        self.assertFalse(cr.should_suspend(len(cr.countable_ids([self.row(1, 5), self.row(2, 6)], NOW))))

    def test_old_unconfirmed_and_already_used_ones_do_not_count(self):
        rows = [self.row(1, 5), self.row(2, 6), self.row(3, 91), self.row(4, 7, "dismissed"), self.row(5, 8, "reported"), self.row(6, 9, used=ago(days=2))]
        self.assertEqual(cr.countable_ids(rows, NOW), [1, 2])

    def test_the_window_is_a_setting(self):
        self.assertEqual(cr.countable_ids([self.row(1, 40)], NOW, window_days=30), []); self.assertEqual(cr.countable_ids([self.row(1, 40)], NOW, window_days=60), [1])

if __name__ == "__main__":
    unittest.main()
