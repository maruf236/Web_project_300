"""No database needed.  Run: python -m unittest discover -s tests -v   (AT-03, AT-04, FR-003..FR-010)"""
import importlib.util, pathlib, unittest
from datetime import date, datetime, timedelta

def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, pathlib.Path(__file__).parent.parent / rel)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
vr, fs = _load("verification_rules", "app/services/verification_rules.py"), _load("file_store", "app/services/file_store.py")

TODAY = date(2026, 12, 1)
_n = [0]
def doc(t, status="verified", exp=None):
    _n[0] += 1
    return {"id": f"d{_n[0]}", "doc_type": t, "status": status, "expires_on": exp, "uploaded_at": datetime(2026, 11, 1) + timedelta(minutes=_n[0])}
def full_student(**over):
    d = {t: doc(t) for t in vr.IDENTITY_DOCS["student"]}; d.update(over); return list(d.values())

class IdentityTests(unittest.TestCase):
    def test_all_documents_and_email_verified(self):
        self.assertEqual(vr.identity_status("student", full_student(), True, TODAY), "verified")

    def test_at04_missing_student_email_is_not_approved(self):
        self.assertEqual(vr.identity_status("student", full_student(), False, TODAY), "pending")

    def test_fr004_student_id_alone_is_not_enough(self):
        self.assertEqual(vr.identity_status("student", [doc("student_id")], True, TODAY), "pending")

    def test_upload_is_not_approval(self):
        docs = [doc(t, "pending") for t in vr.IDENTITY_DOCS["student"]]
        self.assertEqual(vr.identity_status("student", docs, True, TODAY), "pending")

    def test_rejected_wins_even_if_others_missing(self):
        self.assertEqual(vr.identity_status("student", [doc("nid", "rejected")], True, TODAY), "rejected")

    def test_reupload_replaces_rejected_document(self):
        docs = full_student(nid=doc("nid", "rejected")) + [doc("nid", "pending")]
        self.assertEqual(vr.identity_status("student", docs, True, TODAY), "pending")

    def test_expired_enrolment_needs_reverification(self):
        docs = full_student(enrolment=doc("enrolment", "verified", date(2026, 11, 30)))
        self.assertEqual(vr.identity_status("student", docs, True, TODAY), "reverification_required")

    def test_professional_needs_its_own_documents(self):
        docs = [doc(t) for t in vr.IDENTITY_DOCS["professional"]]
        self.assertEqual(vr.identity_status("professional", docs, True, TODAY), "verified")
        self.assertEqual(vr.identity_status("professional", full_student(), True, TODAY), "pending")

    def test_suspended_is_never_overwritten(self):
        self.assertEqual(vr.identity_status("student", full_student(), True, TODAY, current="suspended"), "suspended")

class RiderTests(unittest.TestCase):
    ok = lambda self: [doc("licence", "verified", date(2028, 1, 1)), doc("bike_reg", "verified", date(2028, 1, 1))]

    def test_licence_registration_and_vehicle_verified(self):
        self.assertEqual(vr.rider_status(self.ok(), True, TODAY), "verified")

    def test_at03_provider_without_vehicle_or_documents_is_not_approved(self):
        self.assertEqual(vr.rider_status(self.ok(), False, TODAY), "pending")
        self.assertEqual(vr.rider_status([], True, TODAY), "pending")
        self.assertEqual(vr.rider_status([doc("licence", "pending", date(2028, 1, 1))], True, TODAY), "pending")

    def test_fr010_expired_licence_disables_provider(self):
        docs = [doc("licence", "verified", date(2026, 11, 30)), doc("bike_reg", "verified", date(2028, 1, 1))]
        self.assertEqual(vr.rider_status(docs, True, TODAY), "reverification_required")

    def test_rejected_bike_registration(self):
        docs = [doc("licence", "verified", date(2028, 1, 1)), doc("bike_reg", "rejected", date(2028, 1, 1))]
        self.assertEqual(vr.rider_status(docs, True, TODAY), "rejected")

    def test_optional_vehicle_document_must_be_verified_once_uploaded(self):
        self.assertEqual(vr.rider_status(self.ok() + [doc("vehicle_doc", "pending")], True, TODAY), "pending")

class UploadRuleTests(unittest.TestCase):
    def test_document_type_must_fit_the_account_type(self):
        self.assertIsNotNone(vr.validate_upload("employer_id", "student", None, TODAY)[0])
        self.assertIsNotNone(vr.validate_upload("student_id", "professional", None, TODAY)[0])
        self.assertIsNone(vr.validate_upload("nid", "student", None, TODAY)[0])
        self.assertIsNone(vr.validate_upload("licence", "professional", "2028-01-01", TODAY)[0])

    def test_licence_and_registration_need_a_future_expiry(self):
        for t in ("licence", "bike_reg"):
            self.assertIsNotNone(vr.validate_upload(t, "student", None, TODAY)[0])
            self.assertIsNotNone(vr.validate_upload(t, "student", "2026-12-01", TODAY)[0])
            self.assertIsNone(vr.validate_upload(t, "student", "2027-12-01", TODAY)[0])

    def test_bad_date(self):
        self.assertIsNotNone(vr.validate_upload("nid", "student", "next year", TODAY)[0])

    def test_to_upload_lists_what_is_still_needed(self):
        latest = vr.latest_by_type([doc("nid"), doc("student_id", "rejected")])
        self.assertEqual(vr.to_upload(vr.IDENTITY_DOCS["student"], latest, TODAY), ["student_id", "enrolment"])

class FileTypeTests(unittest.TestCase):
    def test_real_type_comes_from_the_bytes(self):
        self.assertEqual(fs.sniff(b"%PDF-1.7 ..."), ("pdf", "application/pdf"))
        self.assertEqual(fs.sniff(b"\xff\xd8\xff\xe0 ..."), ("jpg", "image/jpeg"))
        self.assertEqual(fs.sniff(b"\x89PNG\r\n\x1a\n ..."), ("png", "image/png"))

    def test_scripts_and_other_files_are_rejected(self):
        for bad in (b"<script>alert(1)</script>", b"MZ\x90\x00", b"GIF89a", b""):
            self.assertIsNone(fs.sniff(bad))

    def test_storage_key_blocks_path_tricks(self):
        for bad in ("../../etc/passwd", "a.pdf", "x" * 32 + ".exe", "/abs/path.pdf"):
            with self.assertRaises(ValueError): fs.path_for(bad)
        self.assertTrue(fs.KEY_RE.match("0" * 32 + ".pdf"))

if __name__ == "__main__":
    unittest.main()
