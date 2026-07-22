"""
Tests for Prompt Compiler Engine.
"""

from packages.application.prompt_compiler import PromptCompiler
from packages.domain.models import AgentSpec, Feature, Task


def test_prompt_compiler():
    compiler = PromptCompiler()
    task = Task(feature_id="f1", title="Build AI Controller", description="Create Controller Class")
    feature = Feature(name="PoliceAI")
    agent_spec = AgentSpec(name="CoderAgent", role="Coder", system_prompt="You are a Coder.")

    compiled = compiler.compile(
        task=task,
        agent_spec=agent_spec,
        feature=feature,
        memory_decisions=["Use Unreal Engine 5.8"],
    )

    assert "SYSTEM ROLE: Coder" in compiled
    assert "Build AI Controller" in compiled
    assert "Use Unreal Engine 5.8" in compiled
