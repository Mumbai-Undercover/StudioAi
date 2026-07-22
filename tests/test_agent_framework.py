"""
Tests for First-Class Agent Framework.
"""

from packages.application.agent_framework import (
    ArchitectAgent,
)
from packages.application.model_router import ModelRouter
from packages.domain.models import Feature, Task
from packages.infrastructure.providers.gemini_provider import GeminiProvider


def test_first_class_agents_execution(tmp_path):
    router = ModelRouter(default_fallback="gemini")
    router.register_provider("gemini", GeminiProvider())

    task = Task(feature_id="f100", title="Test Task")
    feature = Feature(name="TestFeature")

    architect = ArchitectAgent(router)
    artifact = architect.execute(task, {"feature": feature})

    assert artifact is not None
    assert artifact.artifact_type == "RFC"
    assert artifact.filepath.exists()
