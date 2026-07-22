"""
Tests for Artifact Manager.
"""

from packages.application.artifact_manager import ArtifactManager


def test_artifact_manager_storage(tmp_path):
    mgr = ArtifactManager(storage_root=tmp_path)
    artifact = mgr.store_artifact(
        feature_id="f1",
        name="Architecture_RFC",
        artifact_type="RFC",
        content="System Design Document",
    )

    assert artifact.filepath.exists()
    assert artifact.metadata["sha256"] is not None
    assert mgr.get_artifact(artifact.id) is not None
