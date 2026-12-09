"""The data the backend returns must contain every field the frontend screens expect. Owner: Tamim (Week 7).
No database needed: backend field names are read from the route/service code, frontend field names from the sample
(mock) objects in frontend/src/features/*Api.js, which were written from the same contract. SKIPS without the frontend folder."""
import ast, pathlib, re, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rbac_scan as rs

FE = rs.ROOT / "frontend" / "src" / "features"

def backend_keys(rel, func):
    """String keys of the first dict literal inside a function (what the API returns)."""
    tree = ast.parse((rs.ROOT / rel).read_text())
    fn = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func)
    d = next(n for n in ast.walk(fn) if isinstance(n, ast.Dict))
    return {k.value for k in d.keys if isinstance(k, ast.Constant)}

def frontend_keys(rel, anchor):
    """Keys of the sample object that starts with `anchor` (for example "const t = {")."""
    text = (FE / rel).read_text()
    start = text.index(anchor) + len(anchor)
    depth, end = 1, start
    while depth and end < len(text):                      # find the matching closing brace (the samples contain ${...} templates)
        depth += {"{": 1, "}": -1}.get(text[end], 0); end += 1
    body = re.sub(r"`[^`]*`|'[^']*'", "''", text[start:end - 1])      # drop string contents so only the field names remain
    parts = (re.match(r"\s*(\w+)", piece) for piece in body.split(","))        # "name: value" and the short form "name"
    return {m.group(1) for m in parts if m}

@unittest.skipUnless(FE.is_dir(), "the frontend folder is not in this repository")
class ShapeTests(unittest.TestCase):
    def test_trip(self):
        be = backend_keys("app/services/trip_service.py", "trip_json")
        self.assertEqual(be, frontend_keys("trips/tripsApi.js", "const t = {"))           # exactly the contract

    def test_complaint(self):
        self.assertEqual(backend_keys("app/services/case_service.py", "complaint_json"), frontend_keys("complaints/complaintsApi.js", "const c = {"))

    def test_no_show(self):
        be = backend_keys("app/services/case_service.py", "no_show_json")
        self.assertEqual(be, frontend_keys("complaints/complaintsApi.js", "const n = {"))

    def test_payment_history(self):
        be = backend_keys("app/routes/payments.py", "mine")
        self.assertTrue(frontend_keys("payments/paymentsApi.js", "[{ id: 'p1', ") | {"id"} <= be)

    def test_the_payment_history_screen_reads_only_fields_that_exist(self):
        be = backend_keys("app/routes/payments.py", "mine")
        used = set(re.findall(r"\br\.(\w+)", (FE / "payments" / "PaymentHistoryPage.jsx").read_text()))
        self.assertEqual(sorted(used - be), [])

    def test_trip_screens_read_only_fields_that_exist(self):
        be = backend_keys("app/services/trip_service.py", "trip_json")
        for page in ("LiveTripPage.jsx", "TripHistoryPage.jsx"):
            used = set(re.findall(r"\b(?:trip|t)\.(\w+)", (FE / "trips" / page).read_text())) - {"id"} | {"id"}
            self.assertEqual(sorted(used - be), [], page)

    def test_complaint_screen_reads_only_fields_that_exist(self):
        be = backend_keys("app/services/case_service.py", "no_show_json") | backend_keys("app/services/case_service.py", "complaint_json")
        used = set(re.findall(r"\br\.(\w+)", (FE / "complaints" / "ComplaintsPage.jsx").read_text()))
        self.assertEqual(sorted(used - be), [])

if __name__ == "__main__":
    unittest.main()
