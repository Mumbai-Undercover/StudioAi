"""
Reviewer Agent for Code Audits and Security Analysis.
"""

from typing import Any

from packages.application.agent_framework import ReviewAgent as AppReviewAgent
from packages.application.model_router import ModelRouter


class ReviewerAgent(AppReviewAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        super().__init__(model_router=router, **kwargs)
