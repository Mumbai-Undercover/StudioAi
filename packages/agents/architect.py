"""
Architect Agent for System Design, RFCs, and Module Boundaries.
"""

from typing import Any

from packages.application.agent_framework import ArchitectAgent as AppArchitectAgent
from packages.application.model_router import ModelRouter


class ArchitectAgent(AppArchitectAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        super().__init__(model_router=router, **kwargs)
