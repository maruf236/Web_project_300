"""Fare calculation engine (FR-030, FR-031, FR-027). Owner: Ali (Week 6). Pure functions: no Flask, no database.

  base fare for a trip      = BDT 10 x kilometres ridden BY THE STUDENT (the student's own requested route)
  the provider's price rule = the provider fixed a price for the whole route that is the base fare, less, or zero.
                              price_factor = offer fare / offer base fare   (between 0 and 1)
  final fare for the student = base fare of the student's trip x price_factor, rounded to 0.01, never above the
                              fare the provider set for the whole route.
Examples: provider charges the full base (factor 1.0), student rides 4 km -> BDT 40.00.
          provider charges half (factor 0.5), student rides 4 km -> BDT 20.00.   Provider charges 0 -> BDT 0.00."""
from decimal import Decimal, ROUND_HALF_UP

BASE_RATE_BDT_PER_KM = Decimal("10")      # same value as Config.BASE_RATE_BDT_PER_KM used when offers are published

def money(x):
    return Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def km_from_meters(m):
    return (Decimal(str(m)) / Decimal(1000)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)

def base_fare(km):
    return money(Decimal(str(km)) * BASE_RATE_BDT_PER_KM)

def price_factor(offer_fare, offer_base_fare):
    base = Decimal(str(offer_base_fare))
    if base <= 0:
        return Decimal(0)
    return max(Decimal(0), min(Decimal(1), Decimal(str(offer_fare)) / base))

def final_fare(student_km, offer_fare, offer_base_fare):
    price = money(base_fare(student_km) * price_factor(offer_fare, offer_base_fare))
    return min(price, money(offer_fare))

def quote(student_m, offer_fare, offer_base_fare):
    """Everything the search result and the booking summary show. student_m = length of the student's route in metres."""
    km = km_from_meters(student_m)
    return {"student_km": km, "base_fare": base_fare(km), "final_fare": final_fare(km, offer_fare, offer_base_fare),
            "rate_per_km": money(BASE_RATE_BDT_PER_KM * price_factor(offer_fare, offer_base_fare))}

def final_fare_from_meters(student_m, offer_fare, offer_base_fare):
    return quote(student_m, offer_fare, offer_base_fare)["final_fare"]
