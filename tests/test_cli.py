"""
Tests for StudioAI CLI commands.
"""

from typer.testing import CliRunner

from apps.cli.main import app

runner = CliRunner()


def test_version_command():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "StudioAI Platform" in result.output


def test_doctor_command():
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 0
    assert "StudioAI System Health Check" in result.output


def test_status_command():
    result = runner.invoke(app, ["status"])
    assert result.exit_code == 0
    assert "StudioAI Project Status" in result.output


def test_init_command(tmp_path):
    result = runner.invoke(app, ["init", "--path", str(tmp_path)])
    assert result.exit_code == 0
    assert (tmp_path / "config" / "project.yaml").exists()
    assert (tmp_path / "config" / "providers.yaml").exists()
    assert (tmp_path / "config" / "workflows.yaml").exists()


def test_feature_command():
    result = runner.invoke(app, ["feature", "PoliceAI"])
    assert result.exit_code == 0
    assert "PoliceAI" in result.output
