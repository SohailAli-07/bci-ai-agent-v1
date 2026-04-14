"""
test_pricing.py
---------------
Unit tests for the fare calculation logic.
These are fast — no API calls, no vector DB needed.

Run: pytest tests/test_pricing.py -v
"""

import pytest
from src.tools.pricing_tool import (
    calculate_fare,
    calculate_flat_rate_fare,
    calculate_per_mile_fare,
    calculate_hourly_fare,
    is_chicago_trip,
    MINIMUM_FARE,
)


class TestChicagoTripDetection:

    def test_chicago_to_ohare_is_flat_rate(self):
        assert is_chicago_trip("Downtown Chicago", "O'Hare Airport") is True

    def test_loop_to_midway_is_flat_rate(self):
        assert is_chicago_trip("The Loop, Chicago", "Midway Airport") is True

    def test_mundelein_to_ohare_is_not_flat_rate(self):
        assert is_chicago_trip("Mundelein, IL 60060", "O'Hare Airport") is False

    def test_naperville_to_downtown_is_not_flat_rate(self):
        assert is_chicago_trip("Naperville, IL", "Downtown Chicago") is False

    def test_river_north_is_chicago(self):
        assert is_chicago_trip("River North, Chicago", "Midway") is True


class TestFlatRateFares:

    def test_sedan_flat_rate(self):
        fare = calculate_flat_rate_fare("sedan")
        assert fare.base_fare == 95.00
        assert fare.trip_type == "flat_rate"

    def test_suv_flat_rate(self):
        fare = calculate_flat_rate_fare("suv")
        assert fare.base_fare == 115.00

    def test_flat_rate_with_cc_fee(self):
        fare = calculate_flat_rate_fare("sedan", payment_method="card")
        expected_total = 95.00 * 1.035
        assert abs(fare.total - round(expected_total, 2)) < 0.01

    def test_flat_rate_no_cc_fee_for_ach(self):
        fare = calculate_flat_rate_fare("sedan", payment_method="ach")
        assert fare.cc_fee == 0
        assert fare.total == 95.00

    def test_flat_rate_with_extra_stop(self):
        fare = calculate_flat_rate_fare("sedan", extra_stops=1)
        assert fare.extra_stops_fee == 15.00
        assert fare.base_fare == 95.00


class TestPerMileFares:

    def test_sedan_27_miles_ohare(self):
        # Mundelein to O'Hare reference trip
        fare = calculate_per_mile_fare(27.0, "sedan", payment_method="ach")
        assert fare.base_fare == 81.00   # 27 × $3.00

    def test_suv_27_miles_ohare(self):
        fare = calculate_per_mile_fare(27.0, "suv", payment_method="ach")
        assert fare.base_fare == 108.00  # 27 × $4.00

    def test_minimum_fare_enforced(self):
        # 5 miles × $3.00 = $15 — below $80 minimum
        fare = calculate_per_mile_fare(5.0, "sedan", payment_method="ach")
        assert fare.base_fare == MINIMUM_FARE

    def test_luxury_rate(self):
        fare = calculate_per_mile_fare(27.0, "luxury", payment_method="ach")
        assert fare.base_fare == 27.0 * 4.50

    def test_cc_fee_applied(self):
        fare = calculate_per_mile_fare(27.0, "sedan", payment_method="card")
        expected_cc = 81.00 * 0.035
        assert abs(fare.cc_fee - expected_cc) < 0.01


class TestHourlyFares:

    def test_sedan_2_hours(self):
        fare = calculate_hourly_fare(2, "sedan", payment_method="ach")
        assert fare.base_fare == 150.00  # 2 × $75

    def test_suv_3_hours(self):
        fare = calculate_hourly_fare(3, "suv", payment_method="ach")
        assert fare.base_fare == 270.00  # 3 × $90

    def test_minimum_2_hours_enforced(self):
        # 1 hour requested — billed as 2
        fare = calculate_hourly_fare(1, "sedan", payment_method="ach")
        assert fare.base_fare == 150.00

    def test_fractional_hours(self):
        fare = calculate_hourly_fare(2.5, "sedan", payment_method="ach")
        assert fare.base_fare == 187.50  # 2.5 × $75


class TestAutoDetectFare:

    def test_chicago_trip_gets_flat_rate(self):
        fare = calculate_fare("Downtown Chicago", "O'Hare Airport", "sedan")
        assert fare.trip_type == "flat_rate"
        assert fare.base_fare == 95.00

    def test_suburban_trip_gets_per_mile(self):
        fare = calculate_fare(
            "Mundelein, IL", "O'Hare Airport",
            "sedan", distance_miles=27
        )
        assert fare.trip_type == "per_mile"
        assert fare.base_fare == 81.00

    def test_hourly_trip_detected(self):
        fare = calculate_fare(
            "Downtown Chicago", "Multiple stops",
            "sedan", hours=3
        )
        assert fare.trip_type == "hourly"
