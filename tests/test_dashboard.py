"""
Tests for StudioAI Production Web Dashboard assets and static mounting.
"""

from pathlib import Path


def test_dashboard_files_exist():
    dashboard_dir = Path("apps/dashboard").resolve()
    assert (dashboard_dir / "index.html").exists()
    assert (dashboard_dir / "styles.css").exists()
    assert (dashboard_dir / "app.js").exists()

    html_content = (dashboard_dir / "index.html").read_text(encoding="utf-8")
    assert "StudioAI Production OS" in html_content
    assert "Production OS v3" in html_content
