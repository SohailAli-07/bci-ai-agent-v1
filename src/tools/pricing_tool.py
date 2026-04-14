"""
pricing_tool.py
---------------
Fare calculation logic for BlackCarIllinois Limousine.
All pricing rules in one place — update rates here only.
"""

from dataclasses import dataclass
from typing import Optional


# ─── Rate tables ─────────────────────────────────────────────

CHICAGO_FLAT_RATES = {
    "sedan":     95.00,
    "suv":       115.00,
    "luxury":    115.00,
}

PER_MILE_RATES = {
    "sedan":     3.00,
    "midsize":   3.50,
    "suv":       4.00,
    "luxury":    4.50,
}

HOURLY_RATES = {
    "sedan":  75.00,
    "suv":    90.00,
}

MINIMUM_FARE    = 80.00
HOURLY_MINIMUM  = 2       # minimum hours for hourly booking
CC_FEE_RATE     = 0.035   # 3.5%
EXTRA_STOP_FEE  = 15.00   # sedan/suv

# Chicago-area airports — these qualify for flat rate from Chicago
CHICAGO_AIRPORTS = ["ord", "o'hare", "mdw", "midway", "ohare"]


@dataclass
class FareBreakdown:
    base_fare: float
    extra_stops_fee: float
    cc_fee: float
    total: float
    trip_type: str          # "flat_rate" | "per_mile" | "hourly"
    vehicle: str
    calculation_notes: str


def is_chicago_trip(pickup: str, dropoff: str) -> bool:
    """
    Determine if a trip qualifies for the Chicago flat rate.
    True if both pickup and dropoff are within Chicago city limits
    or at Chicago-area airports.
    """
    pickup_lower  = pickup.lower()
    dropoff_lower = dropoff.lower()

    chicago_keywords = ["chicago", "loop", "downtown", "river north",
                        "gold coast", "wicker park", "lincoln park",
                        "wrigleyville", "hyde park", "south loop",
                        "west loop", "pilsen", "andersonville"] + CHICAGO_AIRPORTS

    pickup_is_chicago  = any(kw in pickup_lower  for kw in chicago_keywords)
    dropoff_is_chicago = any(kw in dropoff_lower for kw in chicago_keywords)

    return pickup_is_chicago or dropoff_is_chicago


def calculate_per_mile_fare(
    distance_miles: float,
    vehicle: str = "sedan",
    extra_stops: int = 0,
    payment_method: str = "card"
) -> FareBreakdown:
    """Calculate per-mile suburban fare."""
    vehicle = vehicle.lower()
    rate = PER_MILE_RATES.get(vehicle, PER_MILE_RATES["sedan"])

    base_fare = max(distance_miles * rate, MINIMUM_FARE)
    extra_stops_fee = extra_stops * EXTRA_STOP_FEE
    subtotal = base_fare + extra_stops_fee

    cc_fee = subtotal * CC_FEE_RATE if payment_method.lower() == "card" else 0
    total  = subtotal + cc_fee

    notes = (
        f"{distance_miles} miles × ${rate:.2f}/mile = ${distance_miles * rate:.2f}"
    )
    if distance_miles * rate < MINIMUM_FARE:
        notes += f" (minimum fare ${MINIMUM_FARE:.2f} applied)"
    if extra_stops:
        notes += f" + {extra_stops} extra stop(s) × ${EXTRA_STOP_FEE:.2f}"
    if cc_fee:
        notes += f" + 3.5% CC fee ${cc_fee:.2f}"

    return FareBreakdown(
        base_fare=base_fare,
        extra_stops_fee=extra_stops_fee,
        cc_fee=cc_fee,
        total=round(total, 2),
        trip_type="per_mile",
        vehicle=vehicle,
        calculation_notes=notes
    )


def calculate_flat_rate_fare(
    vehicle: str = "sedan",
    extra_stops: int = 0,
    payment_method: str = "card"
) -> FareBreakdown:
    """Calculate Chicago flat rate fare."""
    vehicle_key = "sedan" if "sedan" in vehicle.lower() else "suv"
    base_fare   = CHICAGO_FLAT_RATES.get(vehicle_key, CHICAGO_FLAT_RATES["sedan"])

    extra_stops_fee = extra_stops * EXTRA_STOP_FEE
    subtotal = base_fare + extra_stops_fee

    cc_fee = subtotal * CC_FEE_RATE if payment_method.lower() == "card" else 0
    total  = subtotal + cc_fee

    notes = f"Chicago flat rate ${base_fare:.2f}"
    if extra_stops:
        notes += f" + {extra_stops} extra stop(s) × ${EXTRA_STOP_FEE:.2f}"
    if cc_fee:
        notes += f" + 3.5% CC fee ${cc_fee:.2f}"

    return FareBreakdown(
        base_fare=base_fare,
        extra_stops_fee=extra_stops_fee,
        cc_fee=cc_fee,
        total=round(total, 2),
        trip_type="flat_rate",
        vehicle=vehicle_key,
        calculation_notes=notes
    )


def calculate_hourly_fare(
    hours: float,
    vehicle: str = "sedan",
    extra_stops: int = 0,
    payment_method: str = "card"
) -> FareBreakdown:
    """Calculate hourly rate fare."""
    vehicle_key = "sedan" if "sedan" in vehicle.lower() else "suv"
    rate        = HOURLY_RATES.get(vehicle_key, HOURLY_RATES["sedan"])

    # Enforce minimum hours
    billed_hours = max(hours, HOURLY_MINIMUM)
    base_fare    = billed_hours * rate

    extra_stops_fee = extra_stops * EXTRA_STOP_FEE
    subtotal = base_fare + extra_stops_fee

    cc_fee = subtotal * CC_FEE_RATE if payment_method.lower() == "card" else 0
    total  = subtotal + cc_fee

    notes = f"{billed_hours}hrs × ${rate:.2f}/hr = ${base_fare:.2f}"
    if hours < HOURLY_MINIMUM:
        notes += f" ({HOURLY_MINIMUM}-hour minimum applied)"
    if extra_stops:
        notes += f" + {extra_stops} extra stop(s)"
    if cc_fee:
        notes += f" + 3.5% CC fee"

    return FareBreakdown(
        base_fare=base_fare,
        extra_stops_fee=extra_stops_fee,
        cc_fee=cc_fee,
        total=round(total, 2),
        trip_type="hourly",
        vehicle=vehicle_key,
        calculation_notes=notes
    )


def calculate_fare(
    pickup: str,
    dropoff: str,
    vehicle: str = "sedan",
    distance_miles: Optional[float] = None,
    hours: Optional[float] = None,
    extra_stops: int = 0,
    payment_method: str = "card"
) -> FareBreakdown:
    """
    Main fare calculation entry point.
    Auto-detects trip type (flat rate vs per-mile vs hourly).
    """
    # Hourly booking
    if hours:
        return calculate_hourly_fare(hours, vehicle, extra_stops, payment_method)

    # Chicago flat rate
    if is_chicago_trip(pickup, dropoff):
        return calculate_flat_rate_fare(vehicle, extra_stops, payment_method)

    # Suburban per-mile
    if distance_miles:
        return calculate_per_mile_fare(distance_miles, vehicle, extra_stops, payment_method)

    # Unknown — return minimum fare with note
    return FareBreakdown(
        base_fare=MINIMUM_FARE,
        extra_stops_fee=0,
        cc_fee=MINIMUM_FARE * CC_FEE_RATE if payment_method == "card" else 0,
        total=round(MINIMUM_FARE * (1 + CC_FEE_RATE) if payment_method == "card" else MINIMUM_FARE, 2),
        trip_type="minimum",
        vehicle=vehicle,
        calculation_notes=f"Minimum base fare ${MINIMUM_FARE:.2f} applied — distance needed for exact quote"
    )
