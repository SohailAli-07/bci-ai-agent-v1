"""
main.py
-------
Terminal demo for the BlackCarIllinois AI Agent.
Run this to chat with the agent directly in your terminal.

Usage:
    python main.py
"""

import os
import sys
from pathlib import Path

# Check API key before doing anything
if not os.getenv("OPENAI_API_KEY"):
    print("\nError: OPENAI_API_KEY not set.")
    print("Run: export OPENAI_API_KEY='sk-your-key-here'")
    sys.exit(1)

# Check vector store exists — if not, build it
VECTOR_DB_DIR = Path("data/vectordb")
if not VECTOR_DB_DIR.exists():
    print("\nKnowledge base not found. Building it now...")
    from src.rag.ingestion import build_knowledge_base
    build_knowledge_base()

from src.agents.booking_agent import BCIAgent


def main():
    print("\n" + "="*55)
    print("  BlackCarIllinois Limousine — AI Assistant")
    print("  Type 'quit' to exit | 'reset' to start over")
    print("="*55)
    print("\nAgent: Hi! Welcome to BlackCarIllinois Limousine.")
    print("       I'm Alex, your virtual assistant. I can help")
    print("       you book a trip, get a price quote, or answer")
    print("       any questions about our service. How can I help?\n")

    agent = BCIAgent()

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\nGoodbye! Call us anytime at 773-220-1653.")
            break

        if not user_input:
            continue

        if user_input.lower() == "quit":
            print("\nAgent: Thank you for contacting BlackCarIllinois Limousine!")
            print("       We look forward to serving you. Safe travels!")
            break

        if user_input.lower() == "reset":
            agent.reset()
            print("\nAgent: Starting fresh! How can I help you today?\n")
            continue

        # Get response from agent
        reply = agent.chat(user_input)
        print(f"\nAgent: {reply}\n")


if __name__ == "__main__":
    main()
