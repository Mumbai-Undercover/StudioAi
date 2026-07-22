"""
Tests for Central StateManager.
"""

from packages.core.state_manager import StateManager


def test_state_manager_tracking():
    sm = StateManager.get_instance()
    sm.register_feature("PoliceRadar", "Build radar detection")
    sm.register_artifact("RadarReport", "artifacts/radar.md")

    summary = sm.get_state_summary()
    assert len(summary["active_features"]) >= 1
    assert len(summary["artifacts"]) >= 1
