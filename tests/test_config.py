"""
Tests for StudioAI Configuration Loader.
"""

from packages.core.config import ProjectConfig, ProviderConfig, load_config


def test_load_config_default(tmp_path):
    cfg = load_config(tmp_path)
    assert isinstance(cfg.project_config, ProjectConfig)
    assert isinstance(cfg.provider_config, ProviderConfig)
    assert cfg.project_config.project.name == "StudioAI Project"


def test_load_config_existing_files(tmp_path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()

    project_yaml = config_dir / "project.yaml"
    project_yaml.write_text(
        "project:\n  name: 'Test Project'\n  version: '2.0.0'\n  engine: 'Unreal Engine 5.8'\n"
    )

    cfg = load_config(config_dir)
    assert cfg.project_config.project.name == "Test Project"
    assert cfg.project_config.project.version == "2.0.0"
