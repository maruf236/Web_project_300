"""No database needed.  Run: python -m unittest discover -s tests -v"""
import importlib.util, pathlib, unittest

_spec = importlib.util.spec_from_file_location("notifier", pathlib.Path(__file__).parent.parent / "app/services/notifier.py")
nf = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(nf)

class FakeCur:
    def __init__(self, rows): self.rows, self.log = rows, []
    def execute(self, sql, params=()): self.log.append((" ".join(sql.split()), params))
    def fetchall(self): return self.rows

class RenderTests(unittest.TestCase):
    def test_fills_variables(self):
        title, text, ch = nf.render("payment.confirmed", amount="40.00", origin="A", destination="B")
        self.assertEqual(title, "Payment received"); self.assertIn("BDT 40.00", text); self.assertIn("A to B", text)

    def test_missing_variable_does_not_crash(self):
        self.assertNotIn("{", nf.render("verification.rejected", what="NID")[1])

    def test_unknown_event_is_an_error(self):
        with self.assertRaises(ValueError): nf.render("made.up")

    def test_every_event_has_valid_channels_and_in_app(self):
        for ev, (title, tpl, ch) in nf.EVENTS.items():
            self.assertTrue(set(ch) <= {"in_app", "email", "sms"}, ev); self.assertIn("in_app", ch, ev)

    def test_title_fallback(self):
        self.assertEqual(nf.title_for("trip.started_late"), "Trip started late")

class NotifyTests(unittest.TestCase):
    def test_one_row_per_channel_and_only_in_app_is_sent_immediately(self):
        cur = FakeCur([]); n = nf.notify(cur, "u1", "booking.confirmed", origin="A", destination="B")
        self.assertEqual(n, 3); self.assertEqual([p[1] for _, p in cur.log], ["in_app", "sms", "email"])
        self.assertTrue(all("CASE WHEN" in sql for sql, _ in cur.log))

class DispatchTests(unittest.TestCase):
    rows = [{"id": 1, "channel": "email", "event": "booking.created", "body": "hi", "email": "a@b.co", "phone": "+8801"},
            {"id": 2, "channel": "sms", "event": "payment.confirmed", "body": "paid", "email": "a@b.co", "phone": "+8801"},
            {"id": 3, "channel": "email", "event": "booking.created", "body": "x", "email": "bad", "phone": "+8801"}]

    def test_success_marks_sent_and_failure_counts_attempt(self):
        sent = []
        def email_fn(to, subject, body):
            if to == "bad": raise RuntimeError("smtp down")
            sent.append(("email", to, subject))
        def sms_fn(to, body): sent.append(("sms", to))
        cur = FakeCur(self.rows)
        self.assertEqual(nf.dispatch_pending(cur, email_fn=email_fn, sms_fn=sms_fn), {"sent": 2, "failed": 1})
        self.assertEqual(sent, [("email", "a@b.co", "New booking"), ("sms", "+8801")])
        updates = [sql for sql, _ in cur.log if sql.startswith("UPDATE")]
        self.assertEqual(sum("sent_at = now()" in u for u in updates), 2)
        self.assertEqual(sum("attempts = attempts + 1" in u for u in updates), 1)

if __name__ == "__main__":
    unittest.main()
