"""
Unified AI Provider Contract Interface with Capability Metrics.
"""

from abc import ABC, abstractmethod
from typing import Any


class AIProvider(ABC):
    """Abstract Base Class for all StudioAI AI Provider Adapters."""

    name: str = "BaseProvider"

    # Capability Scoring Attributes (1.0 = cheap, 10.0 = expensive)
    cost_score: float = 5.0
    context_window: int = 128000
    supports_offline: bool = False
    supported_languages: list[str] = ["cpp", "python", "markdown", "yaml"]

    @abstractmethod
    def generate(self, prompt: str, **kwargs: Any) -> str:
        """Generate text or code response from a prompt."""
        pass

    @abstractmethod
    def review(self, code: str, **kwargs: Any) -> str:
        """Review code diff or source string."""
        pass

    @abstractmethod
    def summarize(self, text: str, **kwargs: Any) -> str:
        """Summarize documentation or contextual text."""
        pass

    @abstractmethod
    def embeddings(self, docs: list[str], **kwargs: Any) -> list[list[float]]:
        """Generate vector embeddings for documents."""
        pass

    @abstractmethod
    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        """Process conversational chat messages."""
        pass

    def health_check(self) -> bool:
        """Returns True if provider status is healthy."""
        return True
