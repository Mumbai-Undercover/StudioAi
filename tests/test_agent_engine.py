"""
Tests for Agent Strategy Engine.
"""

from packages.application.agent_engine import AgentEngine
from packages.application.model_router import ModelRouter
from packages.infrastructure.providers.gemini_provider import GeminiProvider


def test_agent_engine_execution():
    router = ModelRouter(default_fallback="gemini")
    router.register_provider("gemini", GeminiProvider())

    agents = AgentEngine(router)
    architect = agents.get_agent("architect")

    assert architect.spec.role == "Architect"
