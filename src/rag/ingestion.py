"""
ingestion.py
------------
Loads all knowledge base documents, chunks them, embeds them,
and stores them in ChromaDB. Run this once to build the knowledge base.
Run again after updating any document in data/knowledge_base/.
"""

import os
from pathlib import Path
from langchain_community.document_loaders import TextLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import Chroma

KNOWLEDGE_BASE_DIR = Path(__file__).parent.parent.parent / "data" / "knowledge_base"
VECTOR_DB_DIR      = Path(__file__).parent.parent.parent / "data" / "vectordb"

CHUNK_SIZE    = 600   # characters per chunk — tuned for policy/pricing docs
CHUNK_OVERLAP = 80    # overlap to preserve context at boundaries
EMBEDDING_MODEL = "text-embedding-3-small"


def load_documents():
    """Load all .txt files from the knowledge base directory."""
    print(f"Loading documents from: {KNOWLEDGE_BASE_DIR}")

    loader = DirectoryLoader(
        str(KNOWLEDGE_BASE_DIR),
        glob="**/*.txt",
        loader_cls=TextLoader,
        loader_kwargs={"encoding": "utf-8"},
        show_progress=True
    )

    docs = loader.load()
    print(f"Loaded {len(docs)} documents")
    return docs


def chunk_documents(docs):
    """Split documents into overlapping chunks."""
    print(f"Chunking {len(docs)} documents...")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunks = splitter.split_documents(docs)
    print(f"Created {len(chunks)} chunks")

    # Log chunk distribution per source file
    sources = {}
    for chunk in chunks:
        source = chunk.metadata.get("source", "unknown")
        filename = Path(source).name
        sources[filename] = sources.get(filename, 0) + 1

    for filename, count in sources.items():
        print(f"  {filename}: {count} chunks")

    return chunks


def build_vectorstore(chunks):
    """Embed chunks and store in ChromaDB."""
    print(f"Embedding {len(chunks)} chunks...")
    print("(This calls the OpenAI API — may take 30–60 seconds)")

    embedder = OpenAIEmbeddings(model=EMBEDDING_MODEL)

    # Remove existing vectorstore if it exists
    if VECTOR_DB_DIR.exists():
        import shutil
        shutil.rmtree(VECTOR_DB_DIR)
        print("Removed existing vector store — rebuilding fresh")

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embedder,
        persist_directory=str(VECTOR_DB_DIR),
        collection_name="bci_knowledge"
    )

    print(f"Vector store saved to: {VECTOR_DB_DIR}")
    print(f"Total vectors stored: {vectorstore._collection.count()}")
    return vectorstore


def build_knowledge_base():
    """
    Full pipeline: load → chunk → embed → store.
    Call this to initialize or refresh the knowledge base.
    """
    print("\n" + "="*50)
    print("  Building BCI Knowledge Base")
    print("="*50)

    docs       = load_documents()
    chunks     = chunk_documents(docs)
    vectorstore = build_vectorstore(chunks)

    print("\n✓ Knowledge base built successfully!")
    print(f"  Documents: {len(docs)}")
    print(f"  Chunks: {len(chunks)}")
    print(f"  Location: {VECTOR_DB_DIR}")
    print("="*50 + "\n")

    return vectorstore


if __name__ == "__main__":
    build_knowledge_base()
