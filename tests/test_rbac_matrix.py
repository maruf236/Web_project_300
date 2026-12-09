"""Access-rights checks (RBAC compliance) for the whole API. Owner: Tamim (Week 7). No database needed: it reads the route code.
Covers AT-02, AT-09, AT-10, FR-002, FR-026, FR-052, FR-053, SEC-001, SEC-002 (backend authorization)."""
import ast, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rbac_scan as rs

ROWS = rs.scan()
find = lambda m, p: next(r for r in ROWS if r["method"] == m and r["path"] == p)

class PolicyTests(unittest.TestCase):
    def test_the_scan_finds_the_routes(self):
        self.assertGreater(len(ROWS), 50)
        self.assertEqual(len({(r["method"], r["path"]) for r in ROWS}), len(ROWS), "two routes have the same method and path")

    def test_every_route_needs_login_except_the_four_public_ones(self):
        public = {(r["method"], r["path"]) for r in ROWS if "require_auth" not in r["guards"]}
        self.assertEqual(public, rs.PUBLIC_ALLOWED)

    def test_at02_only_students_reach_passenger_endpoints(self):
        for m, p in (("POST", "/api/rides/search"), ("POST", "/api/bookings"), ("POST", "/api/bookings/preview"), ("POST", "/api/payments/bkash/create")):
            r = find(m, p)
            self.assertIn("require_category(student)", r["guards"], p)
            self.assertTrue(rs.has(r, "require_verified_identity") and rs.has(r, "require_contact_verified"), p)    # FR-026

    def test_staff_routes_need_the_right_role(self):
        expected = {"/api/admin/users": ("admin",), "/api/admin/reports": ("admin",), "/api/admin/audit": ("admin",),
                    "/api/admin/complaints": ("complaint_officer", "admin"), "/api/admin/no-shows": ("complaint_officer", "admin"),
                    "/api/admin/cancellations": ("complaint_officer", "admin"), "/api/admin/payments": ("payment_reviewer", "admin")}
        admin_rows = [r for r in ROWS if r["path"].startswith("/api/admin/")]
        self.assertGreaterEqual(len(admin_rows), 14)
        for r in admin_rows:
            want = next(v for k, v in expected.items() if r["path"].startswith(k))
            self.assertEqual(rs.staff_roles(r), want, r["path"])
        for p in ("/api/verification/queue", "/api/verification/documents/<uuid:doc_id>/claim", "/api/verification/documents/<uuid:doc_id>/review"):
            self.assertEqual(rs.staff_roles(next(r for r in ROWS if r["path"] == p)), ("verification_officer", "admin"), p)
        self.assertEqual(rs.staff_roles(find("POST", "/api/payments/reconcile")), ("payment_reviewer", "admin"))

    def test_contact_must_be_verified_for_protected_actions(self):          # FR-002
        for m, p in (("POST", "/api/verification/documents"), ("PUT", "/api/verification/vehicle"), ("POST", "/api/offers"),
                     ("POST", "/api/trips/start"), ("POST", "/api/trips/<uuid:trip_id>/location"), ("POST", "/api/trips/<uuid:trip_id>/end"),
                     ("POST", "/api/complaints"), ("POST", "/api/no-shows"), ("POST", "/api/no-shows/<uuid:no_show_id>/respond"),
                     ("POST", "/api/no-shows/<uuid:no_show_id>/appeal"), ("POST", "/api/bookings"), ("POST", "/api/payments/bkash/create")):
            self.assertTrue(rs.has(find(m, p), "require_contact_verified"), (m, p))

    def test_offers_need_an_approved_rider(self):                            # AT-03 (the gate itself)
        for m, p in (("POST", "/api/offers"), ("PATCH", "/api/offers/service")):
            self.assertTrue(rs.has(find(m, p), "approved_provider") and rs.has(find(m, p), "require_verified_identity"), p)

    def test_at09_no_cash_route_exists(self):
        self.assertFalse([r["path"] for r in ROWS if "cash" in r["path"].lower()])

    def test_at10_payment_start_accepts_only_a_booking_id(self):
        tree = ast.parse((rs.ROOT / "app/routes/payments.py").read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CreateIn")
        self.assertEqual([n.target.id for n in cls.body if isinstance(n, ast.AnnAssign)], ["booking_id"])          # no amount, no typed transaction id

    def test_fr053_every_admin_action_is_audited(self):
        changing = [r for r in ROWS if r["path"].startswith("/api/admin/") and r["method"] != "GET"]
        self.assertGreaterEqual(len(changing), 6)
        for r in changing:
            self.assertTrue(r["audited"], r["path"])
        for p in ("/api/verification/documents/<uuid:doc_id>/review", "/api/verification/documents/<uuid:doc_id>/claim"):
            self.assertTrue(next(r for r in ROWS if r["path"] == p)["audited"], p)

    def test_object_notes_point_at_real_routes(self):
        have = {(r["method"], r["path"]) for r in ROWS}
        self.assertEqual([k for k in rs.OBJECT_RULES if k not in have], [])

    def test_matrix_document_is_up_to_date(self):
        doc = (rs.ROOT / "docs" / "12_W7_RBAC_Matrix.md").read_text()
        self.assertEqual(doc, rs.markdown(), "Routes changed. Run: python tests/rbac_scan.py --write")

if __name__ == "__main__":
    unittest.main()
