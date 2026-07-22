"""
Configuration Loading & Environment Profile Validation Tests.
"""

from packages.core.config import load_config


def test_config_profiles_loading(tmp_path):
    config_dir = tmp_path / "config"
    config_dir.mkdir(parents=True, exist_ok=True)

    project_yaml = config_dir / "project.yaml"
    project_yaml.write_text(
        "project:\n  name: TestProfile\n  engine: UE5\nrepositories:\n  game: ../Game\n",
        encoding="utf-8",
    )

    cfg = load_config(config_dir)
    assert cfg.project_config.project.name == "TestProfile"
    assert cfg.project_config.project.engine == "UE5"
