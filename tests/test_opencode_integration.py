"""
Tests for OpenCode AI integration (npm i -g opencode-ai).
"""

from packages.application.capability_registry import CapabilityRegistry
from packages.application.model_router import ModelRouter
from packages.infrastructure.providers.opencode_provider import OpenCodeProvider
from packages.infrastructure.tools.opencode_tool import OpenCodeTool


def test_opencode_capability_registry():
    registry = CapabilityRegistry.get_instance()
    profile = registry.get_profile("opencode")
    assert profile is not None
    assert profile.name == "OpenCode"
    assert "coding" in profile.strengths
    assert "terminal_agent" in profile.strengths
    assert profile.speed_rating >= 9.0


def test_opencode_provider():
    provider = OpenCodeProvider()
    assert provider.name == "OpenCode"
    assert provider.health_check() is True

    # Test generation
    gen = provider.generate("Create police patrol logic in C++")
    assert "OpenCode" in gen

    # Test review
    review = provider.review("void StartPatrol() { }")
    assert "OpenCode" in review

    # Test summarize
    summary = provider.summarize("OpenCode CLI integration test summary")
    assert "OpenCode Summary" in summary


def test_opencode_tool():
    tool = OpenCodeTool()
    assert tool.name == "OpenCodeTool"
    
    # Tool execution with action 'run'
    res = tool.execute("run", prompt="Scaffold Unreal C++ class")
    assert res["success"] is True
    assert "stdout" in res


def test_model_router_with_opencode():
    router = ModelRouter()
    provider = OpenCodeProvider()
    router.register_provider("opencode", provider)

    resolved = router.route("coding")
    assert resolved is not None
