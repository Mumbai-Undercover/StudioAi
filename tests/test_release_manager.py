"""
Tests for ReleaseManager.
"""

from packages.application.release_manager import ReleaseManager


def test_release_manager(tmp_path):
    rm = ReleaseManager(workspace_root=tmp_path)
    res = rm.create_release("1.0.0", "v1.0.0 Production Release")

    assert res["version"] == "1.0.0"
    assert res["tag_name"] == "v1.0.0"
    assert res["status"] == "published"
