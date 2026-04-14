"""
app.py
------
FastAPI server that exposes the BCI agent as a REST API.
Any frontend (website, mobile app, Slack bot) can POST to /chat.

Run with: uvicorn api.app:app --reload
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import uuid

from src.agents.booking_agent import BCIAgent

app = FastAPI(
    title="BlackCarIllinois AI Agent API",
    description="AI-powered customer service and booking assistant for BlackCarIllinois Limousine",
    version="1.0.0"
)

# CORS — allows the BCI website to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://www.blackcarillinois.com", "http://localhost:3000"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

# In-memory session store — one agent instance per customer session
# In production, use Redis for persistence across server restarts
sessions: dict[str, BCIAgent] = {}


# ─── Request / Response models ────────────────────────────────

class ChatRequest(BaseModel):
    session_id: Optional[str] = None   # if None, a new session is created
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    booking_started: bool
    booking_complete: bool


# ─── Endpoints ────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "service": "BlackCarIllinois AI Agent",
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
def health():
    return {"status": "healthy", "active_sessions": len(sessions)}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """
    Send a message to the AI agent and receive a reply.

    - If session_id is omitted, a new session is started
    - session_id is returned in every response — store it client-side
    - The agent remembers the full conversation within a session
    """
    # Create or retrieve session
    session_id = request.session_id or str(uuid.uuid4())

    if session_id not in sessions:
        sessions[session_id] = BCIAgent()

    agent = sessions[session_id]

    # Get reply from agent
    try:
        reply = agent.chat(request.message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    return ChatResponse(
        session_id=session_id,
        reply=reply,
        booking_started=bool(agent.state.get("booking_details")),
        booking_complete=agent.state.get("booking_complete", False)
    )


@app.delete("/session/{session_id}")
def end_session(session_id: str):
    """End a session and clear its conversation history."""
    if session_id in sessions:
        del sessions[session_id]
        return {"status": "session ended"}
    return {"status": "session not found"}
