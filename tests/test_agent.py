"""
test_agent.py
-------------
End-to-end conversation tests for the BCI agent.
These test realistic customer scenarios from start to finish.

NOTE: These tests call the OpenAI API — you need OPENAI_API_KEY set.
Run: pytest tests/test_agent.py -v -s

Skip these in CI to avoid API costs:
    pytest tests/ -v --ignore=tests/test_agent.py
"""

import pytest
import os


# Skip all tests in this file if no API key
pytestmark = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OPENAI_API_KEY not set — skipping live agent tests"
)


@pytest.fixture
def agent():
    """Fresh agent instance for each test."""
    from src.agents.booking_agent import BCIAgent
    return BCIAgent()


class TestPricingQueries:

    def test_ohare_flat_rate_question(self, agent):
        """Customer asks about O'Hare fare from Chicago."""
        reply = agent.chat("How much is a ride from downtown Chicago to O'Hare?")
        # Should mention $95 for sedan
        assert "95" in reply or "flat rate" in reply.lower()

    def test_suburban_trip_question(self, agent):
        """Customer asks about suburban per-mile fare."""
        reply = agent.chat("How much from Mundelein to O'Hare airport?")
        # Should mention per-mile rate and a dollar amount
        assert "$" in reply

    def test_hourly_rate_question(self, agent):
        """Customer asks about hourly rates."""
        reply = agent.chat("Do you have hourly rates? I need a car for an event.")
        assert "75" in reply or "hour" in reply.lower()


class TestPolicyQueries:

    def test_cancellation_policy(self, agent):
        """Customer asks about cancellation."""
        reply = agent.chat("What's your cancellation policy?")
        assert "24" in reply  # should mention 24-hour window

    def test_airport_wait_time(self, agent):
        """Customer asks about flight delay handling."""
        reply = agent.chat("What if my flight is delayed?")
        assert "45" in reply or "grace" in reply.lower() or "track" in reply.lower()

    def test_payment_methods(self, agent):
        """Customer asks how to pay."""
        reply = agent.chat("What payment methods do you accept?")
        assert any(method in reply.lower() for method in ["visa", "cash", "card", "ach"])

    def test_no_show_policy(self, agent):
        """Customer asks about no-show charges."""
        reply = agent.chat("What happens if I don't show up for my ride?")
        assert "100%" in reply or "full fare" in reply.lower()


class TestBookingFlow:

    def test_booking_starts_naturally(self, agent):
        """Agent should start collecting info when customer wants to book."""
        reply = agent.chat("I need a ride tomorrow morning to O'Hare")
        # Agent should ask for missing details
        assert any(word in reply.lower() for word in
                   ["pickup", "address", "time", "where", "what time"])

    def test_agent_remembers_context(self, agent):
        """Agent should remember earlier messages in the conversation."""
        agent.chat("I need an SUV to O'Hare")
        reply = agent.chat("The pickup is from Mundelein, IL")
        # Agent should not ask for vehicle or destination again
        assert "o'hare" in reply.lower() or "mundelein" in reply.lower() \
               or "suv" in reply.lower() or "$" in reply

    def test_booking_collects_required_fields(self, agent):
        """Agent should ask for all required fields before confirming."""
        agent.chat("Book a sedan to O'Hare")
        agent.chat("Pickup from 123 Main St, Chicago")
        agent.chat("Tomorrow at 5am")
        agent.chat("Just me, 2 bags")
        reply = agent.chat("My name is John Smith, phone 312-555-1234")
        # Either asking for email or providing a summary
        assert "email" in reply.lower() or "confirm" in reply.lower() \
               or "summary" in reply.lower() or "@" in reply


class TestFleetQueries:

    def test_vehicle_options(self, agent):
        """Customer asks what vehicles are available."""
        reply = agent.chat("What kind of vehicles do you have?")
        assert any(v in reply.lower() for v in ["sedan", "suv", "escalade", "suburban"])

    def test_vehicle_capacity(self, agent):
        """Customer asks about vehicle capacity for a group."""
        reply = agent.chat("I have 5 passengers plus lots of luggage, what do you recommend?")
        assert "suv" in reply.lower() or "full-size" in reply.lower() \
               or "suburban" in reply.lower() or "expedition" in reply.lower()


class TestServiceAreaQueries:

    def test_chicago_service(self, agent):
        """Customer asks if downtown Chicago is served."""
        reply = agent.chat("Do you serve the Gold Coast area in Chicago?")
        assert any(w in reply.lower() for w in ["yes", "serve", "chicago", "absolutely"])

    def test_wisconsin_service(self, agent):
        """Customer asks about Milwaukee service."""
        reply = agent.chat("Can you take me to Milwaukee?")
        assert "milwaukee" in reply.lower() or "wisconsin" in reply.lower() \
               or "yes" in reply.lower()

    def test_suburbs_service(self, agent):
        """Customer asks about suburban pickup."""
        reply = agent.chat("Do you pick up from Naperville?")
        assert any(w in reply.lower() for w in ["yes", "naperville", "serve", "suburb"])


class TestEdgeCases:

    def test_unknown_question_escalates(self, agent):
        """Agent should provide contact info for questions it can't answer."""
        reply = agent.chat("Do you offer wheelchair accessible vehicles?")
        # Should give contact info when uncertain
        assert "773" in reply or "reservations@" in reply or "contact" in reply.lower()

    def test_complaint_handled_gracefully(self, agent):
        """Agent should handle complaints professionally."""
        reply = agent.chat("My driver was 20 minutes late last week and I'm really upset")
        assert any(w in reply.lower() for w in
                   ["sorry", "apologize", "understand", "help", "resolve"])

    def test_greeting_response(self, agent):
        """Agent should respond naturally to a greeting."""
        reply = agent.chat("Hello")
        assert len(reply) > 20  # should say more than just "hi"
