"""
booking_agent.py
----------------
Core LangGraph agent that handles customer conversations for
BlackCarIllinois Limousine. Routes between tools based on
what the customer needs — booking, pricing, or policy questions.
"""

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferMemory
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from typing import TypedDict, List, Optional
import json

from src.rag.retriever import retrieve_knowledge
from src.tools.pricing_tool import calculate_fare
from src.tools.booking_tool import create_booking_summary
from src.agents.prompts import SYSTEM_PROMPT, BOOKING_EXTRACTION_PROMPT


# ─── State schema ────────────────────────────────────────────
# Every node in the graph reads from and writes to this state dict.

class AgentState(TypedDict):
    messages: List[dict]
    booking_details: dict          # collected trip info
    booking_complete: bool         # flag when all info gathered
    retrieved_context: str         # RAG chunks for this turn
    current_intent: str            # "booking" | "policy" | "pricing" | "general"


# ─── LLM setup ───────────────────────────────────────────────

llm = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0.2,          # slight warmth for natural tone
    streaming=True
)

llm_structured = ChatOpenAI(
    model="gpt-4o-mini",
    temperature=0             # zero temp for structured extraction
)


# ─── Node: classify intent ────────────────────────────────────
# Reads the latest customer message and decides what they need.

def classify_intent(state: AgentState) -> AgentState:
    latest_message = state["messages"][-1]["content"]

    classification_prompt = f"""
Classify this customer message into ONE of these intents:
- booking: customer wants to book or inquire about booking a trip
- pricing: customer asking about prices, rates, or fare estimates
- policy: customer asking about cancellation, wait time, rules, or policies
- general: everything else (fleet, company info, contact, service areas)

Message: "{latest_message}"

Respond with just the intent word. Nothing else.
"""
    response = llm_structured.invoke([HumanMessage(content=classification_prompt)])
    intent = response.content.strip().lower()

    # fallback if LLM responds with something unexpected
    if intent not in ["booking", "pricing", "policy", "general"]:
        intent = "general"

    state["current_intent"] = intent
    return state


# ─── Node: retrieve context ───────────────────────────────────
# Pulls relevant chunks from ChromaDB based on the latest message.

def retrieve_context(state: AgentState) -> AgentState:
    latest_message = state["messages"][-1]["content"]
    context = retrieve_knowledge(latest_message, k=4)
    state["retrieved_context"] = context
    return state


# ─── Node: extract booking details ───────────────────────────
# When intent is "booking", extract structured trip info from the conversation.

def extract_booking_details(state: AgentState) -> AgentState:
    conversation_text = "\n".join([
        f"{m['role'].upper()}: {m['content']}"
        for m in state["messages"]
    ])

    extraction_prompt = BOOKING_EXTRACTION_PROMPT.format(
        conversation=conversation_text
    )

    response = llm_structured.invoke([HumanMessage(content=extraction_prompt)])

    try:
        extracted = json.loads(response.content)
        # Merge with any previously collected details
        current_details = state.get("booking_details", {})
        current_details.update({k: v for k, v in extracted.items() if v})
        state["booking_details"] = current_details
    except json.JSONDecodeError:
        # If extraction fails, keep what we have
        pass

    # Check if we have enough info to complete a booking
    required_fields = ["pickup_location", "dropoff_location", "date", "time"]
    has_required = all(
        state.get("booking_details", {}).get(field)
        for field in required_fields
    )
    state["booking_complete"] = has_required

    return state


# ─── Node: generate response ──────────────────────────────────
# The main response generation node. Combines context + memory + intent.

def generate_response(state: AgentState) -> AgentState:
    # Build the messages list for the LLM
    messages = [SystemMessage(content=SYSTEM_PROMPT)]

    # Add retrieved context if we have it
    if state.get("retrieved_context"):
        context_msg = f"""
RELEVANT COMPANY INFORMATION (use this to answer accurately):
{state['retrieved_context']}

Use the above information to give an accurate, grounded answer.
Do not invent prices, policies, or details not found above.
"""
        messages.append(SystemMessage(content=context_msg))

    # Add booking context if we're in a booking flow
    if state.get("booking_details"):
        details = state["booking_details"]
        collected = [f"- {k}: {v}" for k, v in details.items() if v]
        if collected:
            booking_ctx = "BOOKING DETAILS COLLECTED SO FAR:\n" + "\n".join(collected)
            messages.append(SystemMessage(content=booking_ctx))

    # Add conversation history
    for msg in state["messages"]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))

    # Generate response
    response = llm.invoke(messages)

    # Append assistant response to message history
    state["messages"].append({
        "role": "assistant",
        "content": response.content
    })

    return state


# ─── Node: generate booking summary ───────────────────────────
# When all booking details are collected, generate a clean summary.

def generate_booking_summary(state: AgentState) -> AgentState:
    details = state.get("booking_details", {})
    summary = create_booking_summary(details)

    summary_message = f"""
Great news — I have everything I need to confirm your booking!

{summary}

Does everything look correct? Reply **yes** to confirm and I'll send this to
our dispatch team at reservations@blackcarillinois.com, or let me know if
anything needs to be changed.
"""
    state["messages"].append({
        "role": "assistant",
        "content": summary_message
    })

    return state


# ─── Routing logic ────────────────────────────────────────────

def should_generate_summary(state: AgentState) -> str:
    """Route to summary node if booking is complete, else generate normal response."""
    if state.get("booking_complete") and state.get("current_intent") == "booking":
        return "summarize"
    return "respond"


def route_by_intent(state: AgentState) -> str:
    """Route to booking extraction if booking intent, else go straight to response."""
    intent = state.get("current_intent", "general")
    if intent == "booking":
        return "extract_booking"
    return "respond"


# ─── Build the LangGraph ──────────────────────────────────────

def build_agent():
    graph = StateGraph(AgentState)

    # Add nodes
    graph.add_node("classify",         classify_intent)
    graph.add_node("retrieve",         retrieve_context)
    graph.add_node("extract_booking",  extract_booking_details)
    graph.add_node("respond",          generate_response)
    graph.add_node("summarize",        generate_booking_summary)

    # Entry point
    graph.set_entry_point("classify")

    # Edges
    graph.add_edge("classify", "retrieve")
    graph.add_conditional_edges(
        "retrieve",
        route_by_intent,
        {
            "extract_booking": "extract_booking",
            "respond": "respond"
        }
    )
    graph.add_conditional_edges(
        "extract_booking",
        should_generate_summary,
        {
            "summarize": "summarize",
            "respond": "respond"
        }
    )
    graph.add_edge("respond",   END)
    graph.add_edge("summarize", END)

    return graph.compile()


# ─── Public interface ─────────────────────────────────────────

class BCIAgent:
    """
    Stateful agent wrapper. One instance per customer session.
    Maintains conversation history across multiple turns.
    """

    def __init__(self):
        self.graph = build_agent()
        self.state: AgentState = {
            "messages": [],
            "booking_details": {},
            "booking_complete": False,
            "retrieved_context": "",
            "current_intent": "general"
        }

    def chat(self, user_message: str) -> str:
        """Send a message and get the agent's reply."""
        self.state["messages"].append({
            "role": "user",
            "content": user_message
        })

        # Run the graph
        self.state = self.graph.invoke(self.state)

        # Return the last assistant message
        assistant_messages = [
            m for m in self.state["messages"]
            if m["role"] == "assistant"
        ]
        return assistant_messages[-1]["content"] if assistant_messages else ""

    def reset(self):
        """Start a fresh conversation."""
        self.state = {
            "messages": [],
            "booking_details": {},
            "booking_complete": False,
            "retrieved_context": "",
            "current_intent": "general"
        }
