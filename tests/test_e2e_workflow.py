"""
End-to-End Workflow Tests (Feature -> Workflow -> Artifact -> Graph).
"""

from packages.application.orchestrator import AutonomousOrchestrator
from packages.domain.models import FeatureStatus


def test_end_to_end_feature_workflow_execution(tmp_path):
    orchestrator = AutonomousOrchestrator(workspace_root=tmp_path)
    feature = orchestrator.execute_goal("Build Stealth Movement Component")

    assert feature.name == "BuildStealthMovementComponent"
    assert feature.status == FeatureStatus.REVIEW
    assert len(feature.artifacts) == 3

    # Check generated feature files
    feat_dir = tmp_path / ".studioai" / "features" / "BuildStealthMovementComponent"
    assert (feat_dir / "Research.md").exists()
    assert (feat_dir / "BuildStealthMovementComponentController.cpp").exists()
    assert (feat_dir / "Review.md").exists()
