"""
Abstract Base Tool Interface for StudioAI Tool Engine.
"""

from abc import ABC, abstractmethod
from typing import Any


class BaseTool(ABC):
    """Base Class for all external tool abstractions."""

    name: str = "BaseTool"
    description: str = "Base tool abstraction"

    @abstractmethod
    def execute(self, action: str, **kwargs: Any) -> Any:
        """Execute a tool action."""
        pass
