"""
Researcher Agent for Technical Analysis and Background Investigation.
"""

from typing import Any

from packages.application.agent_framework import ResearchAgent as AppResearchAgent
from packages.application.model_router import ModelRouter


class ResearcherAgent(AppResearchAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        super().__init__(model_router=router, **kwargs)
