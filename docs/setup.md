# Setup Guide

## Prerequisites

- Python 3.11 or higher
- An OpenAI API key ([get one here](https://platform.openai.com/api-keys))
- ~$0.10–$0.50 in OpenAI credits for testing

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/bci-ai-agent.git
cd bci-ai-agent
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv

# Mac / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and add your OpenAI API key:

```
OPENAI_API_KEY=sk-your-key-here
```

---

## Build the Knowledge Base

This step loads the company documents, chunks them, and stores the
vectors in ChromaDB. Run it once before using the agent.

```bash
python -c "from src.rag.ingestion import build_knowledge_base; build_knowledge_base()"
```

Expected output:
```
==================================================
  Building BCI Knowledge Base
==================================================
Loading documents from: data/knowledge_base
Loaded 4 documents
Chunking 4 documents...
Created 42 chunks
  company_info.txt: 12 chunks
  pricing.txt: 10 chunks
  policies.txt: 14 chunks
  service_areas.txt: 6 chunks
Embedding 42 chunks...
Vector store saved to: data/vectordb

✓ Knowledge base built successfully!
==================================================
```

---

## Run the Agent

### Option A — Terminal demo (simplest)

```bash
python main.py
```

You'll see:
```
=======================================================
  BlackCarIllinois Limousine — AI Assistant
  Type 'quit' to exit | 'reset' to start over
=======================================================

Agent: Hi! Welcome to BlackCarIllinois Limousine.
       I'm Alex, your virtual assistant...

You: _
```

### Option B — API server

```bash
uvicorn api.app:app --reload
```

The API starts at `http://localhost:8000`

**Interactive docs:** http://localhost:8000/docs

**Test with curl:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "How much is a ride from Chicago to O Hare?"}'
```

**Test with Python:**
```python
import requests

# Start a new conversation
r = requests.post("http://localhost:8000/chat", json={
    "message": "Hi, I need a ride to O'Hare tomorrow"
})
data = r.json()
print(data["reply"])

# Continue the same conversation
session_id = data["session_id"]
r2 = requests.post("http://localhost:8000/chat", json={
    "session_id": session_id,
    "message": "Pickup from Mundelein, IL at 5am"
})
print(r2.json()["reply"])
```

---

## Run the Tests

### Unit tests only (no API key needed, fast)

```bash
pytest tests/test_pricing.py -v
```

### All tests (requires API key + built knowledge base)

```bash
pytest tests/ -v
```

### Skip live API tests

```bash
pytest tests/ -v --ignore=tests/test_agent.py --ignore=tests/test_retriever.py
```

---

## Updating the Knowledge Base

If you update any file in `data/knowledge_base/`, rebuild the vector store:

```bash
python -c "from src.rag.ingestion import build_knowledge_base; build_knowledge_base()"
```

The old vector store is automatically deleted and rebuilt from scratch.

---

## Troubleshooting

**"OPENAI_API_KEY not set"**
→ Run `export OPENAI_API_KEY='sk-your-key'` before starting

**"Vector store not found"**
→ Run the knowledge base build step above

**"Module not found" errors**
→ Make sure you're running from the project root directory (`bci-ai-agent/`)
→ Make sure your virtual environment is activated

**Slow responses (>5 seconds)**
→ Normal for first response — model warms up. Subsequent responses are faster.
→ If consistently slow, check your OpenAI API rate limits.

**Retrieval returning wrong results**
→ Rebuild the knowledge base: delete `data/vectordb/` and run ingestion again
→ Lower the `SCORE_THRESHOLD` in `.env` (default 0.3)
