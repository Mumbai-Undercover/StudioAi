"""
Tests for SessionManager.
"""

from packages.application.session_manager import SessionManager


def test_session_manager(tmp_path):
    sm = SessionManager(sessions_dir=tmp_path)
    session = sm.create_session("s100", "Build Perception Engine")

    assert session["status"] == "ACTIVE"
    loaded = sm.load_session("s100")

    assert loaded is not None
    assert loaded["goal"] == "Build Perception Engine"
