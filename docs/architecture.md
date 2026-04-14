# Architecture — BCI AI Agent

## Overview

The BCI AI Agent is a **LangGraph-based conversational AI** with a RAG
(Retrieval-Augmented Generation) knowledge layer. It uses a graph-based
state machine to route customer messages through the right processing steps
depending on what the customer is asking about.

---

## System Architecture

```
┌─────────────────────────────────────────────────────┐
│                  Customer Interface                   │
│         (Terminal / FastAPI / Website / SMS)          │
└─────────────────────┬───────────────────────────────┘
                      │  message
                      ▼
┌─────────────────────────────────────────────────────┐
│                  FastAPI Layer                        │
│  • Session management (one agent per customer)       │
│  • Auth + rate limiting                              │
│  • POST /chat → returns reply                        │
└─────────────────────┬───────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────┐
│              LangGraph Agent (BCIAgent)               │
│                                                       │
│  ┌──────────┐    ┌──────────┐    ┌─────────────┐    │
│  │ Classify │───▶│ Retrieve │───▶│  Extract /  │    │
│  │ Intent   │    │ Context  │    │  Respond    │    │
│  └──────────┘    └──────────┘    └──────┬──────┘    │
│                                          │            │
│                                   ┌──────▼──────┐    │
│                                   │  Summarize  │    │
│                                   │  Booking    │    │
│                                   └─────────────┘    │
└─────────────────────────────────────────────────────┘
                      │
          ┌───────────┼───────────┐
          ▼           ▼           ▼
┌──────────────┐ ┌─────────┐ ┌──────────────┐
│  ChromaDB    │ │ Pricing │ │  OpenAI LLM  │
│  Vector DB   │ │  Tool   │ │  GPT-4o-mini │
│  (RAG layer) │ └─────────┘ └──────────────┘
└──────────────┘
       │
┌──────▼──────────────────────────────┐
│         Knowledge Base              │
│  company_info.txt                   │
│  pricing.txt                        │
│  policies.txt                       │
│  service_areas.txt                  │
└─────────────────────────────────────┘
```

---

## LangGraph State Machine

The agent uses a **directed graph with conditional routing**. Every customer
message flows through these nodes:

### Node 1 — Classify Intent
Reads the customer message and classifies it as one of:
- `booking` — customer wants to book or inquire about booking
- `pricing` — asking about costs or fare estimates
- `policy` — asking about policies, rules, or procedures
- `general` — fleet info, company info, service areas

A fast LLM call with `temperature=0` handles this — cheap and consistent.

### Node 2 — Retrieve Context
Embeds the customer message and searches ChromaDB for the most relevant
knowledge chunks (k=4 by default). Returns formatted context string.

This ensures every response is grounded in real company data — not LLM imagination.

### Node 3A — Extract Booking Details (booking intent only)
When intent is `booking`, a structured extraction call pulls trip details
from the conversation: pickup, dropoff, date, time, passengers, vehicle, etc.

Uses `temperature=0` and JSON output for reliable extraction.

### Node 3B — Generate Response (all intents)
The main response generation node. Combines:
- System prompt (persona + rules)
- Retrieved context (RAG chunks)
- Booking details collected so far
- Full conversation history

Produces a natural, helpful reply.

### Node 4 — Summarize Booking (when complete)
When all required booking fields are collected, routes to this node instead
of the normal response node. Generates a clean booking confirmation summary
ready for the customer to review.

---

## RAG Pipeline (Offline)

```
data/knowledge_base/*.txt
        │
        ▼  DirectoryLoader
   Raw Documents
        │
        ▼  RecursiveCharacterTextSplitter
              chunk_size=600, overlap=80
   Chunks (List[Document])
        │
        ▼  OpenAIEmbeddings (text-embedding-3-small)
   Vectors (1536-dimensional float arrays)
        │
        ▼  Chroma.from_documents()
   ChromaDB (saved to data/vectordb/)
```

**Why chunk_size=600?**
Policy and pricing documents have dense, specific information.
600 characters preserves enough context per chunk without pulling in
irrelevant neighboring content. Tested against smaller (300) and larger
(1000) sizes — 600 gave the best retrieval precision for this content type.

**Why overlap=80?**
~13% overlap. Enough to catch sentences that span chunk boundaries
(common in bullet-pointed policy text) without significantly inflating
storage or retrieval noise.

---

## Session Management

Each customer gets their own `BCIAgent` instance stored in a Python dict
keyed by `session_id` (UUID). The agent holds the full `AgentState`:

```python
AgentState = {
    "messages":        [],     # full conversation history
    "booking_details": {},     # extracted trip details
    "booking_complete": False, # flag when ready to confirm
    "retrieved_context": "",   # RAG chunks from last turn
    "current_intent": "general"
}
```

**Production note:** The current implementation stores sessions in-memory.
For production with multiple server instances or restarts, replace with
Redis using `redis.set(session_id, json.dumps(state))`.

---

## Technology Decisions

| Decision | Choice | Why |
|---|---|---|
| Agent framework | LangGraph | Explicit state machine — easier to debug than LangChain agents |
| Vector store | ChromaDB | Zero-config local setup; swap for Pinecone in production |
| Embedding model | text-embedding-3-small | Best cost/quality ratio for English text |
| LLM | GPT-4o-mini | 10x cheaper than GPT-4o; sufficient quality for RAG tasks |
| API framework | FastAPI | Async, auto-docs, Pydantic validation — industry standard |
| Temperature | 0.2 (response) / 0 (extraction) | Low creativity for factual assistant; zero for structured extraction |

---

## Future Architecture (Production)

For a production deployment serving real customers 24/7:

```
Customer (SMS via Twilio)
         │
         ▼
   AWS API Gateway
         │
         ▼
   ECS Fargate (FastAPI containers, auto-scaling)
         │
         ├──▶ Pinecone (managed vector DB, no maintenance)
         │
         ├──▶ OpenAI API (embeddings + LLM)
         │
         ├──▶ Redis (session state, persists across restarts)
         │
         └──▶ Moovs API (booking dispatch)

Monitoring:
   Langfuse (LLM tracing + hallucination detection)
   CloudWatch (latency, error rates, costs)
   PagerDuty (alerts for P0 issues)
```
