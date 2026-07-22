"""
Coding Agent for Production Implementation Code.
"""

from typing import Any

from packages.application.agent_framework import CodingAgent as AppCodingAgent
from packages.application.model_router import ModelRouter


class CoderAgent(AppCodingAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        super().__init__(model_router=router, **kwargs)
