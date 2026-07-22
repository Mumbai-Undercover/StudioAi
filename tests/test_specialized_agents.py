"""
Tests for Dedicated Specialized Agents in packages/agents/.
"""

from packages.agents.architect import ArchitectAgent
from packages.agents.coder import CoderAgent
from packages.agents.documenter import DocumenterAgent
from packages.agents.planner import PlannerAgent
from packages.agents.researcher import ResearcherAgent
from packages.agents.reviewer import ReviewerAgent
from packages.agents.tester import TesterAgent
from packages.application.model_router import ModelRouter
from packages.domain.models import Feature, Task
from packages.infrastructure.providers.claude_provider import ClaudeProvider
from packages.infrastructure.providers.gemini_provider import GeminiProvider
from packages.infrastructure.providers.openai_provider import OpenAIProvider


def test_specialized_agents_execution(tmp_path):
    router = ModelRouter()
    router.register_provider("chatgpt", OpenAIProvider())
    router.register_provider("gemini", GeminiProvider())
    router.register_provider("claude", ClaudeProvider())

    agents = [
        ArchitectAgent(model_router=router),
        ResearcherAgent(model_router=router),
        CoderAgent(model_router=router),
        ReviewerAgent(model_router=router),
        TesterAgent(model_router=router),
        DocumenterAgent(model_router=router),
        PlannerAgent(model_router=router),
    ]

    feature = Feature(name="RadarFeature")
    task = Task(
        feature_id=feature.id, title="Build Radar System", description="Design radar system"
    )

    for agent in agents:
        artifact = agent.execute(task, {"feature": feature, "code_content": "void foo() {}"})
        assert artifact is not None
        assert artifact.filepath is not None
        assert len(artifact.name) > 0
