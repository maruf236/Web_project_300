"""The traceability matrix must not point at files or tests that do not exist. Owner: Tamim (Week 7). No database needed."""
import pathlib, re, unittest
ROOT = pathlib.Path(__file__).resolve().parent.parent
RTM = (ROOT / "docs" / "13_W7_RTM.md").read_text()
TEST_REF = re.compile(r"`(tests/[a-z_0-9]+\.py)::([A-Za-z0-9_]+)\.([A-Za-z0-9_]+)`")
FILE_REF = re.compile(r"`((?:app|db|docs|tests|frontend)/[^`\s:]+\.(?:py|js|jsx|sql|md)|requests_[a-z0-9_]+\.http)`")

class RtmTests(unittest.TestCase):
    def test_every_test_named_in_the_matrix_exists(self):
        refs = TEST_REF.findall(RTM)
        self.assertGreater(len(refs), 30)
        for path, cls, method in refs:
            f = ROOT / path
            self.assertTrue(f.exists(), f"{path} is missing")
            text = f.read_text()
            self.assertIn(f"class {cls}", text, f"{path} has no class {cls}")
            self.assertIn(f"def {method}(", text, f"{path} has no test {method}")

    def test_every_file_named_in_the_matrix_exists(self):
        files = set(FILE_REF.findall(RTM))
        self.assertGreater(len(files), 40)
        self.assertEqual([f for f in sorted(files) if not (ROOT / f).exists() and not f.startswith("frontend/") ] , [])
        frontend = [f for f in files if f.startswith("frontend/")]
        if (ROOT / "frontend").is_dir():
            self.assertEqual([f for f in sorted(frontend) if not (ROOT / f).exists()], [])

    def test_all_eighteen_acceptance_tests_are_listed(self):
        for n in range(1, 19):
            self.assertRegex(RTM, rf"\| AT-{n:02d} \|", f"AT-{n:02d} is missing from the matrix")

    def test_every_sr_section_is_covered(self):
        for req in ("FR-001..FR-010", "FR-011..FR-016", "FR-017..FR-025", "FR-026..FR-029", "FR-030..FR-031", "FR-032..FR-035", "FR-036..FR-041",
                    "FR-042..FR-043", "FR-044..FR-046", "FR-047..FR-051", "FR-052..FR-053", "SEC-001", "SEC-003", "SEC-005", "SEC-006", "SEC-007", "NFR-001"):
            self.assertIn(req, RTM, req)

if __name__ == "__main__":
    unittest.main()
