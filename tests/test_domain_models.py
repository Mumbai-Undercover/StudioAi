"""
Tests for StudioAI Domain Models.
"""

from packages.domain.models import (
    Artifact,
    Feature,
    FeatureStatus,
    Task,
)


def test_feature_creation():
    feature = Feature(name="PoliceAI", git_branch="feature/police-ai")
    assert feature.name == "PoliceAI"
    assert feature.status == FeatureStatus.DRAFT
    assert len(feature.tasks) == 0


def test_task_artifact_relationship():
    task = Task(feature_id="f1", title="Design Architecture")
    artifact = Artifact(
        feature_id="f1",
        name="Architecture_RFC",
        artifact_type="RFC",
        filepath="docs/RFC.md",
    )
    task.artifacts.append(artifact)

    assert len(task.artifacts) == 1
    assert task.artifacts[0].name == "Architecture_RFC"
