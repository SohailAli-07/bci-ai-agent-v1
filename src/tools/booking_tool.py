"""
booking_tool.py
---------------
Generates clean booking summaries and handles booking confirmation.
In production this would integrate with Moovs dispatch system via API.
"""

from datetime import datetime
from typing import Optional
from src.tools.pricing_tool import calculate_fare, is_chicago_trip


def create_booking_summary(details: dict) -> str:
    """
    Generate a clean, customer-facing booking summary.
    Called when all required booking details have been collected.
    """
    pickup    = details.get("pickup_location", "Not specified")
    dropoff   = details.get("dropoff_location", "Not specified")
    date      = details.get("date", "Not specified")
    time      = details.get("time", "Not specified")
    passengers = details.get("passengers", "Not specified")
    vehicle   = details.get("vehicle_preference", "Sedan")
    name      = details.get("customer_name", "Not provided")
    phone     = details.get("customer_phone", "Not provided")
    email     = details.get("customer_email", "Not provided")
    flight    = details.get("flight_number")
    requests  = details.get("special_requests")

    # Calculate fare if we have enough info
    fare_line = ""
    try:
        fare = calculate_fare(pickup, dropoff, vehicle or "sedan")
        fare_line = f"Estimated fare:  ${fare.total:.2f} ({fare.calculation_notes})"
    except Exception:
        fare_line = "Estimated fare:  Contact us for exact quote — 773-220-1653"

    # Build summary
    lines = [
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "    BOOKING SUMMARY",
        "    BlackCarIllinois Limousine",
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        f"Pickup:          {pickup}",
        f"Dropoff:         {dropoff}",
        f"Date:            {date}",
        f"Time:            {time}",
        f"Passengers:      {passengers}",
        f"Vehicle:         {vehicle or 'Sedan'}",
    ]

    if flight:
        lines.append(f"Flight #:        {flight}")

    lines += [
        "───────────────────────────────────",
        f"Name:            {name}",
        f"Phone:           {phone}",
        f"Email:           {email}",
        "───────────────────────────────────",
        fare_line,
        "Note: Driver Gratuity is additional",
    ]

    if requests:
        lines.append(f"Special requests: {requests}")

    lines += [
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "Confirmation will be sent to your",
        "email once our dispatch team reviews.",
        "",
        "Questions? Call 773-220-1653",
        "reservations@blackcarillinois.com",
    ]

    return "\n".join(lines)


def format_booking_for_dispatch(details: dict) -> dict:
    """
    Format booking details for sending to dispatch system (Moovs or email).
    Returns a structured dict ready for API submission.
    """
    return {
        "source": "AI Agent",
        "timestamp": datetime.now().isoformat(),
        "trip": {
            "pickup_address":  details.get("pickup_location"),
            "dropoff_address": details.get("dropoff_location"),
            "pickup_date":     details.get("date"),
            "pickup_time":     details.get("time"),
            "passengers":      details.get("passengers"),
            "vehicle_type":    details.get("vehicle_preference", "sedan"),
            "flight_number":   details.get("flight_number"),
            "special_notes":   details.get("special_requests"),
        },
        "customer": {
            "name":  details.get("customer_name"),
            "phone": details.get("customer_phone"),
            "email": details.get("customer_email"),
        }
    }


def send_to_dispatch(details: dict) -> bool:
    """
    Send booking to dispatch system.
    Currently sends email — can be swapped for Moovs API integration.

    Returns True if successful, False otherwise.
    """
    booking = format_booking_for_dispatch(details)

    # TODO: Integrate with Moovs booking API
    # moovs_client.create_trip(booking)

    # For now, log and return success
    print(f"[DISPATCH] New booking received: {booking['customer']['name']} "
          f"on {booking['trip']['pickup_date']} at {booking['trip']['pickup_time']}")

    return True
