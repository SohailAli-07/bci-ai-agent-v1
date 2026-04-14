"""
policy_tool.py
--------------
Structured policy lookup tool.
Returns specific policy answers as clean formatted strings
rather than raw document chunks.
"""

# Structured policy data — single source of truth
# If a policy changes, update it here only.

POLICIES = {
    "cancellation": {
        "title": "Cancellation Policy",
        "summary": "Free cancellation with 24+ hours notice. 100% charge within 24 hours.",
        "details": [
            "Cancel 24+ hours before pickup → No charge, full refund",
            "Cancel within 24 hours of pickup → 100% of full fare charged",
            "No-show (not present at pickup) → 100% fare + 15% driver gratuity",
        ],
        "keywords": ["cancel", "cancellation", "refund", "charge", "no-show", "no show"]
    },

    "wait_time": {
        "title": "Wait Time Policy",
        "summary": "45-min grace at airports, 15-min grace everywhere else. Then $1/min.",
        "details": [
            "Airport pickups: 45-minute grace period after actual flight landing",
            "Non-airport pickups: 15-minute grace period from scheduled time",
            "After grace period: $1.00 per minute wait fee",
            "Flight delays: We track your flight — delay time does NOT count against you",
            "Flight cancelled: Contact us immediately at 773-220-1653",
        ],
        "keywords": ["wait", "waiting", "late", "delay", "grace", "airport pickup", "flight"]
    },

    "on_time_guarantee": {
        "title": "100% On-Time Guarantee",
        "summary": "If we're 15+ minutes late on a non-airport trip, your ride is free.",
        "details": [
            "Non-airport trips: 15+ minutes late = your trip is FREE",
            "Airport pickups: We adjust to your flight time — not applicable to delays",
            "No questions asked, no hassle — we stand behind our commitment",
        ],
        "keywords": ["guarantee", "late", "on time", "on-time", "free trip", "promise"]
    },

    "extra_stops": {
        "title": "Extra Stop Policy",
        "summary": "Additional stops are $15 each for Sedan/SUV.",
        "details": [
            "Sedan / SUV: $15 per extra stop",
            "Stretch Limousine: $25 per extra stop",
            "Executive Van: $30 per extra stop",
            "Limo Bus: $40 per extra stop",
            "Extra stops must be on or near the route — detour stops may incur mileage",
        ],
        "keywords": ["stop", "extra stop", "additional stop", "detour", "multiple stops"]
    },

    "payment": {
        "title": "Payment Policy",
        "summary": "All major cards accepted. 3.5% CC fee. No fee for ACH/bank transfer.",
        "details": [
            "Accepted: Visa, Mastercard, American Express, Discover, Cash, ACH",
            "Credit card processing fee: 3.5% added to total",
            "ACH / bank transfer: No processing fee",
            "Corporate accounts: Monthly invoicing available",
            "Driver Gratuity is always additional and at customer's discretion",
        ],
        "keywords": ["payment", "pay", "card", "cash", "fee", "processing", "gratuity", "tip"]
    },

    "smoking": {
        "title": "Smoking Policy",
        "summary": "Smoking and vaping are strictly prohibited. $250+ cleaning fee applies.",
        "details": [
            "Smoking and vaping are strictly prohibited in all vehicles",
            "Violation: Minimum $250 cleaning fee charged to booking card",
            "This applies to all passengers in the vehicle",
        ],
        "keywords": ["smoke", "smoking", "vape", "vaping", "cigarette"]
    },

    "alcohol": {
        "title": "Alcohol Policy",
        "summary": "Alcohol is permitted for passengers 21 and older.",
        "details": [
            "Alcohol is permitted for passengers of legal drinking age (21+)",
            "Consumption by minors is strictly prohibited",
            "Please drink responsibly",
        ],
        "keywords": ["alcohol", "drink", "beer", "wine", "liquor", "drinking"]
    },

    "luggage": {
        "title": "Luggage / Bags",
        "summary": "Sedan fits 2-3 bags. Full-Size SUV fits 6+ bags.",
        "details": [
            "Sedan (Volvo S90, Mercedes E-Class, etc): 2-3 standard bags",
            "Midsize SUV: 4-5 bags",
            "Full-Size SUV (Expedition, Suburban, Yukon XL): 6 bags",
            "Luxury Full-Size SUV (Escalade ESV, Navigator): 6-7 bags",
            "For oversized or excessive luggage, contact us in advance",
        ],
        "keywords": ["luggage", "bags", "suitcase", "baggage", "trunk", "space"]
    },

    "child_seat": {
        "title": "Child Safety Seats",
        "summary": "We do not provide child seats. Customers must bring their own.",
        "details": [
            "Child safety seats are NOT provided — customers must supply their own",
            "Illinois law requires proper car seats for children under age 8 or under 4'9\"",
            "Please notify us when booking if you will bring a car seat",
            "Our chauffeur will assist with installation if needed",
        ],
        "keywords": ["child", "children", "baby", "infant", "car seat", "booster", "kid"]
    },

    "reservations": {
        "title": "Reservation Policy",
        "summary": "24-hour advance booking preferred. Last-minute available based on availability.",
        "details": [
            "Advance reservations: 24 hours notice preferred",
            "Last-minute requests: Accommodated based on driver availability",
            "Interstate trips (WI, IN): 48-72 hours notice recommended",
            "Book via phone (773-220-1653), email, or website",
        ],
        "keywords": ["book", "booking", "reserve", "reservation", "advance", "last minute"]
    },
}


def get_policy(topic: str) -> str:
    """
    Look up a specific policy by topic keyword.
    Returns a formatted policy string or a fallback contact message.

    Args:
        topic: keyword describing what policy to look up

    Returns:
        Formatted policy string
    """
    topic_lower = topic.lower()

    # Find matching policy
    for policy_key, policy in POLICIES.items():
        if any(kw in topic_lower for kw in policy["keywords"]):
            return _format_policy(policy)

    # No match found
    return (
        "I don't have a specific policy on that in my knowledge base. "
        "For the most accurate answer, please contact us directly:\n"
        "Phone: 773-220-1653\n"
        "Email: reservations@blackcarillinois.com"
    )


def _format_policy(policy: dict) -> str:
    """Format a policy dict into a readable string."""
    lines = [
        f"**{policy['title']}**",
        f"{policy['summary']}",
        "",
    ]
    for detail in policy["details"]:
        lines.append(f"• {detail}")
    return "\n".join(lines)


def list_all_policies() -> str:
    """Return a summary of all available policies."""
    topics = [f"• {p['title']}: {p['summary']}" for p in POLICIES.values()]
    return "Here's a summary of our key policies:\n\n" + "\n".join(topics)
