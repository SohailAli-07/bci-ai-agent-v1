"""
conversation.py
---------------
Manages conversation history for the BCI agent.
Keeps the last N turns in memory to stay within LLM token limits
while preserving enough context for a natural conversation.
"""

from typing import List, Optional
from dataclasses import dataclass, field


MAX_HISTORY_TURNS = 20    # keep last 20 turns (10 customer + 10 agent)
MAX_CHARS_PER_MSG = 2000  # truncate very long messages


@dataclass
class Turn:
    role: str      # "user" or "assistant"
    content: str


@dataclass
class ConversationMemory:
    """
    Sliding window conversation history.
    Older turns are dropped to keep the context window manageable.
    """
    turns: List[Turn] = field(default_factory=list)
    max_turns: int = MAX_HISTORY_TURNS

    def add_user_message(self, content: str):
        """Add a customer message to history."""
        # Truncate if very long (edge case — copy-pastes etc)
        if len(content) > MAX_CHARS_PER_MSG:
            content = content[:MAX_CHARS_PER_MSG] + "...[truncated]"
        self.turns.append(Turn(role="user", content=content))
        self._trim()

    def add_assistant_message(self, content: str):
        """Add an agent response to history."""
        if len(content) > MAX_CHARS_PER_MSG:
            content = content[:MAX_CHARS_PER_MSG] + "...[truncated]"
        self.turns.append(Turn(role="assistant", content=content))
        self._trim()

    def _trim(self):
        """Keep only the most recent N turns."""
        if len(self.turns) > self.max_turns:
            # Always drop oldest pairs (user + assistant) together
            excess = len(self.turns) - self.max_turns
            self.turns = self.turns[excess:]

    def to_dict_list(self) -> List[dict]:
        """Convert to list of dicts — format expected by LangChain."""
        return [{"role": t.role, "content": t.content} for t in self.turns]

    def get_last_user_message(self) -> Optional[str]:
        """Get the most recent customer message."""
        for turn in reversed(self.turns):
            if turn.role == "user":
                return turn.content
        return None

    def format_as_text(self) -> str:
        """Format conversation as readable text — useful for debugging."""
        lines = []
        for turn in self.turns:
            prefix = "Customer" if turn.role == "user" else "Agent"
            lines.append(f"{prefix}: {turn.content}")
        return "\n".join(lines)

    def reset(self):
        """Clear all history."""
        self.turns = []

    @property
    def turn_count(self) -> int:
        """Total number of turns (user + assistant combined)."""
        return len(self.turns)

    @property
    def is_empty(self) -> bool:
        return len(self.turns) == 0
