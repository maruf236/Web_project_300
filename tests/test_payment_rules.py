"""No database needed.  Run: python -m unittest discover -s tests -v   (FR-033, FR-034, AT-10)"""
import importlib.util, pathlib, unittest
_spec = importlib.util.spec_from_file_location("payment_rules", pathlib.Path(__file__).parent.parent / "app/services/payment_rules.py")
pr = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(pr)

DONE = {"statusCode": "0000", "statusMessage": "Successful", "transactionStatus": "Completed", "amount": "40.00", "merchantInvoiceNumber": "RV-abc", "trxID": "T1"}

class OutcomeTests(unittest.TestCase):
    def test_only_a_completed_answer_with_code_0000_counts_as_paid(self):
        self.assertEqual(pr.gateway_outcome(DONE), "completed")
        self.assertEqual(pr.gateway_outcome({**DONE, "statusCode": "2001"}), "pending")
        self.assertEqual(pr.gateway_outcome({**DONE, "transactionStatus": "Initiated"}), "pending")

    def test_explicit_failure_is_failed(self):
        for s in ("Failed", "Cancelled", "Expired"):
            self.assertEqual(pr.gateway_outcome({"statusCode": "0000", "transactionStatus": s}), "failed")

    def test_errors_and_junk_never_mark_a_customer_as_failed(self):
        for resp in ({"errorCode": "2065", "errorMessage": "token expired"}, {}, None, "oops", {"statusCode": "9999"}):
            self.assertEqual(pr.gateway_outcome(resp), "pending")

class AmountTests(unittest.TestCase):
    def test_amount_and_invoice_must_be_ours(self):
        self.assertTrue(pr.amounts_match(DONE, "40.00", "RV-abc")); self.assertTrue(pr.amounts_match(DONE, 40, "RV-abc"))
        self.assertFalse(pr.amounts_match(DONE, "41.00", "RV-abc")); self.assertFalse(pr.amounts_match(DONE, "40.00", "RV-other"))
        self.assertFalse(pr.amounts_match({**DONE, "amount": "abc"}, "40.00", "RV-abc"))

class DecideTests(unittest.TestCase):
    def test_at10_the_url_status_alone_never_confirms(self):
        for cb in ("success", "SUCCESS", None, "completed"):
            self.assertEqual(pr.decide(cb, "pending", {}, "40.00", "RV-abc"), "wait")     # even "success" in the URL waits for bKash's own answer

    def test_confirm_only_when_bkash_says_completed_and_amounts_match(self):
        self.assertEqual(pr.decide("success", "completed", DONE, "40.00", "RV-abc"), "confirm")
        self.assertEqual(pr.decide("success", "completed", DONE, "99.00", "RV-abc"), "mismatch")

    def test_failure_or_cancel_in_the_url_fails_the_attempt_unless_bkash_says_paid(self):
        for cb in ("failure", "cancel", "Cancelled"):
            self.assertEqual(pr.decide(cb, "pending", {}, "40.00", "RV-abc"), "fail")
            self.assertEqual(pr.decide(cb, "completed", DONE, "40.00", "RV-abc"), "confirm")   # money was taken: it wins
        self.assertEqual(pr.decide(None, "failed", {}, "40.00", "RV-abc"), "fail")

    def test_status_names(self):
        self.assertEqual(pr.norm_status(" Success "), "success"); self.assertIn("success", pr.SUCCESS)

if __name__ == "__main__":
    unittest.main()
