"""Every API call the frontend makes must exist in the backend with the same HTTP method. Owner: Tamim (Week 7).
No database needed: it reads the frontend source and the backend route code. SKIPS if the frontend folder is not in this repository.
Calls that the frontend already makes but the backend does not have yet are listed in KNOWN_MISSING (they must really be missing)."""
import pathlib, re, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import rbac_scan as rs

SRC = rs.ROOT / "frontend" / "src"
# frontend calls whose backend endpoint is not built yet (planned, not a mistake)
KNOWN_MISSING = {("POST", "/api/auth/recover"): "password recovery has no backend yet",
                 ("PATCH", "/api/profile"): "profile editing has no backend yet"}
VERB = {"get": "GET", "post": "POST", "patch": "PATCH", "apiBlob": "GET"}
CALL = re.compile(r"""\b(get|post|patch|apiBlob|api)\(\s*[`'"](/api/[^`'"?]*)""")

def frontend_calls():
    found = set()
    for f in SRC.rglob("*.js*"):
        if f.name.endswith(".test.js"):
            continue
        for line in f.read_text().splitlines():
            for verb, path in CALL.findall(line):
                m = re.search(r"method:\s*'(\w+)'", line)
                method = VERB.get(verb) or (m.group(1).upper() if m else "GET")
                found.add((method, re.sub(r"\$\{[^}]*\}", "X", path)))
    return found

def backend_patterns():
    return [(r["method"], re.compile("^" + re.sub(r"<[^>]+>", "[^/]+", r["path"]) + "$")) for r in rs.scan()]

def exists(call, patterns):
    return any(m == call[0] and p.match(call[1]) for m, p in patterns)

@unittest.skipUnless(SRC.is_dir(), "the frontend folder is not in this repository")
class ContractTests(unittest.TestCase):
    def test_the_scan_sees_the_frontend_calls(self):
        self.assertGreater(len(frontend_calls()), 30)

    def test_every_frontend_call_exists_in_the_backend(self):
        patterns = backend_patterns()
        missing = sorted(c for c in frontend_calls() if not exists(c, patterns) and c not in KNOWN_MISSING)
        self.assertEqual(missing, [], "The frontend calls endpoints the backend does not have (or with another method)")

    def test_the_known_missing_list_is_honest(self):
        patterns = backend_patterns()
        built = [c for c in KNOWN_MISSING if exists(c, patterns)]
        self.assertEqual(built, [], "These are built now: remove them from KNOWN_MISSING")
        self.assertTrue(set(KNOWN_MISSING) <= frontend_calls(), "The frontend no longer calls these: remove them from KNOWN_MISSING")

if __name__ == "__main__":
    unittest.main()
