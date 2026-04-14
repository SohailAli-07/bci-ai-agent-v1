# BlackCarIllinois AI Booking Agent

An AI-powered customer service and booking assistant for **BlackCarIllinois Limousine** — a Chicago-based black car and chauffeur service. Built with LangChain, OpenAI, and ChromaDB, this agent handles trip booking, pricing quotes, policy questions, and general inquiries through a natural conversational interface.

> **Why I built this:** I run BlackCarIllinois Limousine and wanted to automate customer inquiries that come in 24/7 — pricing questions, cancellation policies, airport pickup details. Instead of missing leads at 2am, the agent handles it instantly. This project also reflects my transition from Data Engineering into AI/GenAI engineering.

---

## Live Demo

```
Customer: Hi, I need a ride from downtown Chicago to O'Hare tomorrow at 6am
Agent:    Good morning! I'd be happy to help you book that trip.
          For a Sedan from downtown Chicago to O'Hare, our flat rate is $95.
          For a Full-Size SUV it's $115. Both include all airport fees.
          Which vehicle would you prefer, and what's the best number to reach you?

Customer: What happens if my flight is delayed?
Agent:    No worries at all — we track your flight in real time.
          For airport pickups, you get a 45-minute grace period after your
          actual landing time before any wait fees apply. After that,
          it's $1/minute. We've got you covered.
```

---

## Features

- **Natural trip booking** — customers describe their trip in plain English, agent collects all required details
- **Real-time pricing quotes** — flat rates, hourly, per-mile suburban rates calculated on the fly
- **Policy Q&A** — cancellation policy, wait times, extra stops, payment methods, fleet info
- **Conversation memory** — remembers context across the full conversation (no repeating yourself)
- **RAG-powered knowledge base** — all answers grounded in actual company policies, no hallucination
- **Booking summary** — generates a clean trip summary the customer can confirm before booking
- **Graceful handoff** — knows when to escalate to a human dispatcher

---

## Tech Stack

| Layer | Technology |
|---|---|
| AI Framework | LangChain + LangGraph |
| LLM | OpenAI GPT-4o-mini |
| Embeddings | OpenAI text-embedding-3-small |
| Vector Store | ChromaDB (local) / Pinecone (production) |
| Memory | LangChain ConversationBufferMemory |
| API | FastAPI |
| Language | Python 3.11+ |

---

## Project Structure

```
bci-ai-agent/
│
├── src/
│   ├── agents/
│   │   ├── booking_agent.py      # Main LangGraph agent with tool routing
│   │   └── prompts.py            # System prompts and persona definition
│   │
│   ├── rag/
│   │   ├── ingestion.py          # Document loading, chunking, embedding
│   │   ├── retriever.py          # Similarity search + hybrid retrieval
│   │   └── vectorstore.py        # ChromaDB setup and management
│   │
│   ├── tools/
│   │   ├── pricing_tool.py       # Fare calculation logic
│   │   ├── booking_tool.py       # Booking confirmation and summary
│   │   └── policy_tool.py        # Policy retrieval tool
│   │
│   └── memory/
│       └── conversation.py       # Conversation history management
│
├── data/
│   └── knowledge_base/
│       ├── company_info.txt      # Company overview, contact, fleet
│       ├── pricing.txt           # All pricing tiers and rates
│       ├── policies.txt          # Cancellation, wait time, T&C
│       └── service_areas.txt     # Chicago, suburbs, interstate coverage
│
├── api/
│   └── app.py                    # FastAPI server — POST /chat endpoint
│
├── tests/
│   ├── test_pricing.py           # Unit tests for fare calculations
│   ├── test_retriever.py         # Retrieval quality tests
│   └── test_agent.py             # End-to-end conversation tests
│
├── config/
│   └── settings.py               # Environment config
│
├── main.py                       # Run the agent in terminal (demo mode)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Getting Started

### 1. Clone the repo

```bash
git clone https://github.com/sohailAli-07/bci-ai-agent.git
cd bci-ai-agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up environment variables

```bash
cp .env.example .env
# Add your OpenAI API key to .env
```

### 4. Build the knowledge base

```bash
python -c "from src.rag.ingestion import build_knowledge_base; build_knowledge_base()"
# This chunks and embeds all company docs into ChromaDB
```

### 5. Run the agent

```bash
# Terminal demo mode
python main.py

# API server mode
uvicorn api.app:app --reload
# Then POST to http://localhost:8000/chat
```

---

## How It Works

### Architecture Overview

```
Customer message
      │
      ▼
 LangGraph Agent
      │
      ├─── RAG Retriever ──► ChromaDB (company knowledge)
      │         │
      │    relevant chunks
      │         │
      ├─── Pricing Tool ──► fare calculation
      │
      ├─── Booking Tool ──► trip summary + confirmation
      │
      └─── LLM (GPT-4o-mini) ──► natural language response
                                        │
                                        ▼
                                 Customer reply
```

### The RAG Layer

All company knowledge (pricing, policies, fleet, service areas) is chunked, embedded using OpenAI's `text-embedding-3-small`, and stored in ChromaDB. When a customer asks anything about the company, the agent retrieves the most relevant knowledge chunks and grounds its answer in them — preventing hallucination.

### The Booking Flow

```
1. Customer describes trip
2. Agent extracts: pickup, dropoff, date/time, vehicle preference, passenger count
3. Pricing tool calculates fare based on trip type (airport/hourly/per-mile)
4. Agent presents quote with breakdown
5. Customer confirms → booking summary generated
6. Summary sent to reservations@blackcarillinois.com (or Moovs integration)
```

---

## Pricing Logic

The agent uses structured pricing rules — not guesswork:

| Trip Type | Sedan | Full-Size SUV |
|---|---|---|
| Chicago flat rate (incl. airports) | $95 | $115 |
| Hourly (2hr min) | $75/hr | $90/hr |
| Suburban per-mile | $3.00/mile | $4.00/mile |
| Luxury SUV (Escalade/Navigator) | — | $4.50/mile |
| Minimum base fare | $80 | $80 |

Extra stops: +$15 | CC processing: +3.5% | ACH: no fee

---

## Example API Usage

```python
import requests

response = requests.post("http://localhost:8000/chat", json={
    "session_id": "customer_001",
    "message": "How much is a ride from Mundelein to O'Hare?"
})

print(response.json())
# {
#   "reply": "From Mundelein (60060) to O'Hare is approximately 27 miles.
#             For a Sedan that comes to $81.00 (27 miles × $3.00/mile).
#             For a Full-Size SUV it's $108.00 (27 miles × $4.00/mile).
#             Our minimum base fare is $80, so the Sedan would be $81.
#             Which vehicle works best for you?",
#   "session_id": "customer_001",
#   "booking_started": false
# }
```

---

## What I Learned Building This

- Designing a **LangGraph agent** with conditional tool routing — the agent decides whether to retrieve from the knowledge base, calculate a price, or collect booking details based on what the customer says
- **RAG grounding** to eliminate hallucination in a customer-facing context — every policy answer cites the source chunk
- Managing **conversation state** across multiple turns — the agent remembers earlier messages so customers don't repeat themselves
- Balancing **agent autonomy vs guardrails** — the agent is helpful and natural but won't invent prices or policies

---

## Future Improvements

- [ ] Twilio SMS integration — customers text in and get AI replies
- [ ] Moovs booking API integration — confirmed bookings auto-create in the dispatch system
- [ ] Flight tracking — real-time delay detection for airport pickups
- [ ] Multi-language support — Spanish for broader Chicago market
- [ ] Admin dashboard — view all conversations and booking intents

---

## About

Built by **Sohail** — Senior Data Engineer transitioning into AI/GenAI Engineering.
BlackCarIllinois Limousine | Chicago, IL | 773-220-1653 | www.blackcarillinois.com

Connect: [LinkedIn](https://linkedin.com/in/sohail-ali-550a8a225/) | [GitHub](https://github.com/sohailAli-07)
