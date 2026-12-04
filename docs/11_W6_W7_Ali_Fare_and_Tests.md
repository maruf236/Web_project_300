# Weeks 6-7 - Ali Ahsan Maruf: Fare Calculation Engine, Concurrency and Spatial Tests

## Week 6: fare engine (FR-027, FR-030, FR-031)
`app/services/fare.py` (pure rules, no database).
- Base fare of a trip = BDT 10 x kilometres the STUDENT rides (the length of the student's own requested route).
- The provider fixed one price for the whole route (the base fare, less, or zero). Its ratio to the route's base fare is the `price_factor` (0 to 1).
- Final fare = base fare of the student's trip x price_factor, rounded to 0.01, never above the provider's whole-route price.
- Examples: provider charges full base, student rides 4 km -> BDT 40.00. Provider charges half -> 20.00. Provider charges 0 -> 0.00.

Where it is connected (no new tables, no new endpoints):
| File | Change |
|---|---|
| `app/routes/search.py` | `fareBdt` is now the final fare for the student's route. New fields: `baseFareBdt`, `ratePerKm`, `studentKm`. `routeKm` still holds the provider's whole route |
| `app/routes/bookings.py` | The booking preview (`finalFareBdt`) and the stored booking fare use the same final fare. The provider gets a `booking.created` notification |
| `app/services/booking_rules.py` | `reserve_seat(..., fare_bdt=None)`: stores the fare it is given, or the offer fare when none is given (old calls keep working) |
| `app/routes/offers.py` | NOT changed: it already enforces fare <= BDT 10 x route km when an offer is published |
| `frontend/.../SearchPage.jsx` | Shows "Your trip X km" using `studentKm` |

The bKash payment amount comes from `bookings.fare_bdt` (Sarwar, Week 5), so the student pays exactly the fare shown at booking.

## Week 7: tests (AT-05 to AT-08, AT-12)
| Test file | Needs database | What it proves |
|---|---|---|
| `tests/test_fare.py` | no | Fare rules: 10/km, rounding, less, zero, clamps |
| `tests/test_spatial_cases.py` | no | AT-06, AT-07, AT-08 tables: 999/1000 m, not contained, 79.99/80.00%, check order, routing failure |
| `tests/test_spatial_db.py` | yes | The real PostGIS SQL: AT-05 Service OFF, AT-07 B-C-X, sub-route below 80%, full route 100%, 85% passes and 75% fails, time window, unverified provider |
| `tests/test_stress_db.py` | yes | 100 students on one seat; 5 offers x 40 students; cancel racing with new bookings; hold release racing with bookings; double cancel. After each: live bookings + free seats = 1 and no deadlock |

Run `python -m unittest discover -s tests -v`. The two database files skip themselves if PostgreSQL is not reachable. They create temporary rows and delete them afterwards.

## Not verified in my environment
There was no PostgreSQL, so `test_spatial_db.py` and `test_stress_db.py` were written but NOT run. Run them once on your machine and fix anything they find.
