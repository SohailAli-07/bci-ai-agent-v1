"""
test_retriever.py
-----------------
Tests for RAG retrieval quality.
Verifies that the right knowledge chunks are retrieved for common queries.

These tests require the vector DB to be built first:
    python -c "from src.rag.ingestion import build_knowledge_base; build_knowledge_base()"

Also requires OPENAI_API_KEY (embedding API calls).
Run: pytest tests/test_retriever.py -v
"""

import pytest
import os
from pathlib import Path

pytestmark = pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY") or
    not Path("data/vectordb").exists(),
    reason="OPENAI_API_KEY not set or vector DB not built"
)


@pytest.fixture(scope="module")
def retriever():
    """Load retriever once for all tests in this module."""
    from src.rag.retriever import retrieve_knowledge, retrieve_with_metadata
    return retrieve_knowledge, retrieve_with_metadata


class TestRetrievalAccuracy:

    def test_cancellation_policy_retrieved(self, retriever):
        retrieve, _ = retriever
        context = retrieve("What is the cancellation policy?")
        assert "24" in context
        assert "100%" in context or "full fare" in context.lower()

    def test_pricing_retrieved_for_ohare(self, retriever):
        retrieve, _ = retriever
        context = retrieve("How much is a ride to O'Hare?")
        assert "95" in context or "115" in context or "flat rate" in context.lower()

    def test_wait_time_policy_retrieved(self, retriever):
        retrieve, _ = retriever
        context = retrieve("What happens if my flight is delayed?")
        assert "45" in context or "grace" in context.lower()

    def test_fleet_info_retrieved(self, retriever):
        retrieve, _ = retriever
        context = retrieve("What SUVs do you have?")
        assert any(v in context for v in ["Suburban", "Expedition", "Escalade", "Yukon"])

    def test_service_area_retrieved(self, retriever):
        retrieve, _ = retriever
        context = retrieve("Do you serve Milwaukee Wisconsin?")
        assert "Milwaukee" in context or "Wisconsin" in context

    def test_payment_info_retrieved(self, retriever):
        retrieve, _ = retriever
        context = retrieve("What payment methods do you accept?")
        assert any(m in context for m in ["Visa", "cash", "ACH", "card"])

    def test_empty_context_for_off_topic(self, retriever):
        retrieve, _ = retriever
        # Completely irrelevant query should return low-relevance or empty context
        context = retrieve("How do I make pasta carbonara?")
        # Either empty or very short — should not return relevant BCI info
        assert len(context) < 200 or context == ""


class TestRetrievalScores:

    def test_cancellation_score_above_threshold(self, retriever):
        _, retrieve_meta = retriever
        results = retrieve_meta("cancel my booking", k=3)
        top_score = results[0][1] if results else 0
        assert top_score >= 0.3, f"Top score too low: {top_score}"

    def test_pricing_score_above_threshold(self, retriever):
        _, retrieve_meta = retriever
        results = retrieve_meta("how much does a sedan cost", k=3)
        top_score = results[0][1] if results else 0
        assert top_score >= 0.3, f"Top score too low: {top_score}"

    def test_correct_source_for_pricing(self, retriever):
        _, retrieve_meta = retriever
        results = retrieve_meta("flat rate to O'Hare from Chicago", k=2)
        sources = [Path(doc.metadata.get("source", "")).stem for doc, _ in results]
        assert "pricing" in sources

    def test_correct_source_for_policy(self, retriever):
        _, retrieve_meta = retriever
        results = retrieve_meta("cancellation within 24 hours", k=2)
        sources = [Path(doc.metadata.get("source", "")).stem for doc, _ in results]
        assert "policies" in sources
