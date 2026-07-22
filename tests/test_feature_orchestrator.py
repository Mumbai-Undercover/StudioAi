"""
Tests for FeatureOrchestrator.
"""

from packages.application.feature_orchestrator import FeatureOrchestrator
from packages.domain.models import FeatureStatus


def test_feature_orchestrator_pipeline(tmp_path):
    fo = FeatureOrchestrator(workspace_root=tmp_path)
    feature = fo.build_feature("Build Police Radar Detection", create_pull_request=True)

    assert feature.name == "BuildPoliceRadarDetection"
    assert feature.status == FeatureStatus.REVIEW
    assert len(feature.artifacts) == 3
