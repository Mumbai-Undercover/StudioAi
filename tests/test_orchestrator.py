"""
Tests for Autonomous Orchestrator Engine.
"""

from packages.application.orchestrator import AutonomousOrchestrator
from packages.domain.models import FeatureStatus


def test_autonomous_orchestrator_goal_execution(tmp_path):
    orchestrator = AutonomousOrchestrator(workspace_root=tmp_path)
    goal = "Build Police AI Perception System"

    feature = orchestrator.execute_goal(goal)

    assert feature.name == "BuildPoliceAiPerception"
    assert feature.status == FeatureStatus.REVIEW
    assert len(feature.artifacts) == 3
    assert len(feature.tasks) == 3

    # Check generated files
    feat_dir = tmp_path / ".studioai" / "features" / "BuildPoliceAiPerception"
    assert (feat_dir / "Research.md").exists()
    assert (feat_dir / "BuildPoliceAiPerceptionController.cpp").exists()
    assert (feat_dir / "Review.md").exists()
