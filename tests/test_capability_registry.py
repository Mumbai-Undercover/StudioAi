"""
Tests for CapabilityRegistry and Cost Optimizer.
"""

from packages.application.capability_registry import CapabilityRegistry


def test_capability_registry():
    reg = CapabilityRegistry.get_instance()
    profiles = reg.list_profiles()
    assert len(profiles) >= 5

    best_offline = reg.find_best_provider_for_capability("coding", require_offline=True)
    assert best_offline.lower() in ("ollama", "qwen")
