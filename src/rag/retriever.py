"""
retriever.py
------------
Retrieves relevant knowledge chunks from ChromaDB.
Uses semantic similarity search — returns the most relevant
chunks for a given customer query.
"""

from pathlib import Path
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

VECTOR_DB_DIR   = Path(__file__).parent.parent.parent / "data" / "vectordb"
EMBEDDING_MODEL = "text-embedding-3-small"

# Module-level cache — only load vectorstore once per process
_vectorstore = None


def get_vectorstore():
    """Load the vectorstore from disk (cached after first load)."""
    global _vectorstore

    if _vectorstore is None:
        if not VECTOR_DB_DIR.exists():
            raise FileNotFoundError(
                "Vector store not found. Run ingestion first:\n"
                "  python -c \"from src.rag.ingestion import build_knowledge_base; build_knowledge_base()\""
            )

        embedder = OpenAIEmbeddings(model=EMBEDDING_MODEL)
        _vectorstore = Chroma(
            persist_directory=str(VECTOR_DB_DIR),
            embedding_function=embedder,
            collection_name="bci_knowledge"
        )

    return _vectorstore


def retrieve_knowledge(query: str, k: int = 4, score_threshold: float = 0.3) -> str:
    """
    Search the knowledge base and return formatted context string.

    Args:
        query: The customer's message or question
        k: Number of chunks to retrieve
        score_threshold: Minimum similarity score (0-1) to include a chunk

    Returns:
        Formatted string of relevant knowledge chunks
    """
    vectorstore = get_vectorstore()

    # Similarity search with relevance scores
    results = vectorstore.similarity_search_with_relevance_scores(query, k=k)

    # Filter by score threshold — don't include low-quality matches
    filtered = [
        (doc, score) for doc, score in results
        if score >= score_threshold
    ]

    if not filtered:
        return ""

    # Format chunks into a readable context block
    context_parts = []
    for i, (doc, score) in enumerate(filtered, 1):
        source = Path(doc.metadata.get("source", "unknown")).stem
        context_parts.append(
            f"[{source} — relevance: {score:.2f}]\n{doc.page_content}"
        )

    return "\n\n---\n\n".join(context_parts)


def retrieve_with_metadata(query: str, k: int = 4) -> list:
    """
    Returns raw (document, score) tuples — useful for debugging
    retrieval quality or building evaluation datasets.
    """
    vectorstore = get_vectorstore()
    return vectorstore.similarity_search_with_relevance_scores(query, k=k)


def test_retrieval():
    """Quick retrieval test — run this to verify the knowledge base works."""
    test_queries = [
        "What is the cancellation policy?",
        "How much is a ride to O'Hare?",
        "Do you serve Milwaukee?",
        "What SUVs do you have?",
        "Is there a wait time fee at the airport?",
    ]

    print("\nRetrieval Test Results")
    print("=" * 50)

    for query in test_queries:
        print(f"\nQuery: {query}")
        results = retrieve_with_metadata(query, k=2)
        for doc, score in results:
            source = Path(doc.metadata.get("source", "?")).stem
            preview = doc.page_content[:80].replace("\n", " ")
            print(f"  Score {score:.3f} | {source} | {preview}...")


if __name__ == "__main__":
    test_retrieval()
