"""
Tests for Context Engine Prompt Assembly.
"""

from packages.application.context_engine import ContextEngine
from packages.domain.models import Feature, Task


def test_context_engine_assembly():
    engine = ContextEngine()
    task = Task(feature_id="f1", title="Implement Police AI", description="Setup AI Controller")
    feature = Feature(name="PoliceAI", git_branch="feature/police-ai")

    context = engine.build_context(
        task=task,
        feature=feature,
        past_decisions=["Use Behavior Trees for Police AI"],
    )

    prompt = engine.assemble_prompt(context, "Generate C++ Header file.")
    assert "Implement Police AI" in prompt
    assert "PoliceAI" in prompt
    assert "Use Behavior Trees for Police AI" in prompt
