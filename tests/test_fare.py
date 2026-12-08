"""No database needed.  Run: python -m unittest discover -s tests -v   (FR-030, FR-031)"""
import importlib.util, pathlib, unittest
from decimal import Decimal as D
_spec = importlib.util.spec_from_file_location("fare", pathlib.Path(__file__).parent.parent / "app/services/fare.py")
fare = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(fare)

class BaseFareTests(unittest.TestCase):
    def test_fr030_ten_taka_per_km(self):
        self.assertEqual(fare.base_fare(D("4")), D("40.00")); self.assertEqual(fare.base_fare(D("0.5")), D("5.00"))

    def test_rounding_is_half_up_to_two_decimals(self):
        self.assertEqual(fare.base_fare(D("1.2345")), D("12.35")); self.assertEqual(fare.base_fare(D("1.2344")), D("12.34"))

    def test_metres_to_km(self):
        self.assertEqual(fare.km_from_meters(4000), D("4.000")); self.assertEqual(fare.km_from_meters(1234.5678), D("1.235"))

class FinalFareTests(unittest.TestCase):
    def test_provider_charges_the_full_base_fare(self):
        self.assertEqual(fare.final_fare(D("4"), D("100"), D("100")), D("40.00"))   # provider route 10 km, student rides 4 km

    def test_fr031_provider_charges_less(self):
        self.assertEqual(fare.final_fare(D("4"), D("50"), D("100")), D("20.00"))
        self.assertEqual(fare.final_fare(D("4"), D("75"), D("100")), D("30.00"))

    def test_fr031_provider_charges_zero(self):
        self.assertEqual(fare.final_fare(D("4"), D("0"), D("100")), D("0.00"))

    def test_student_never_pays_more_than_the_provider_set_for_the_whole_route(self):
        self.assertEqual(fare.final_fare(D("11"), D("100"), D("100")), D("100.00"))   # tolerance: student km slightly above route km

    def test_bad_offer_base_does_not_crash(self):
        self.assertEqual(fare.final_fare(D("4"), D("10"), D("0")), D("0.00"))

    def test_factor_is_clamped_between_zero_and_one(self):
        self.assertEqual(fare.price_factor(D("150"), D("100")), D("1")); self.assertEqual(fare.price_factor(D("-5"), D("100")), D("0"))

    def test_quote_has_everything_the_screens_show(self):
        q = fare.quote(4000, D("50.00"), D("100.00"))
        self.assertEqual((q["student_km"], q["base_fare"], q["final_fare"], q["rate_per_km"]), (D("4.000"), D("40.00"), D("20.00"), D("5.00")))

    def test_final_fare_never_exceeds_base_fare_of_the_trip(self):
        for offer, base in ((100, 100), (50, 100), (0, 100), (99.99, 100)):
            q = fare.quote(3333, D(str(offer)), D(str(base))); self.assertLessEqual(q["final_fare"], q["base_fare"])

if __name__ == "__main__":
    unittest.main()
