"""
Conversation History Service for AI Interactions.
"""

from datetime import UTC, datetime
from typing import Any


class ConversationHistoryService:
    """Manages chat messages and conversation history threads."""

    def __init__(self) -> None:
        self._history: list[dict[str, Any]] = []

    def append_message(self, role: str, content: str, agent_name: str = "User") -> None:
        self._history.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "role": role,
                "agent_name": agent_name,
                "content": content,
            }
        )

    def get_recent_messages(self, limit: int = 10) -> list[dict[str, Any]]:
        return self._history[-limit:]
