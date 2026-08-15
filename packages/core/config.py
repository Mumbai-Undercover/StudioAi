"""
StudioAI Core Configuration Loader and Pydantic Data Models.
"""

import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


def load_dotenv_file(env_path: Path | str = ".env", override: bool = False) -> None:
    """Loads key-value pairs from a .env file into os.environ."""
    path = Path(env_path).resolve()
    if not path.exists():
        return
    try:
        content = path.read_text(encoding="utf-8")
        for line in content.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip("'\"")
            if key and (override or key not in os.environ):
                os.environ[key] = value
    except Exception:
        pass


class ProjectSettings(BaseModel):
    name: str = "StudioAI Project"
    version: str = "0.1.0"
    engine: str = "Unreal Engine 5.8"


class RepositorySettings(BaseModel):
    game: str = "../MumbaiUndercover"
    docs: str = "../docs"
    github_org: str = "https://github.com/Mumbai-Undercover"


class SystemSettings(BaseModel):
    artifacts_dir: str = ".studioai/artifacts"
    log_level: str = "INFO"


class ProjectConfig(BaseModel):
    project: ProjectSettings = Field(default_factory=ProjectSettings)
    repositories: RepositorySettings = Field(default_factory=RepositorySettings)
    settings: SystemSettings = Field(default_factory=SystemSettings)


class ProviderConfig(BaseModel):
    providers: dict[str, str] = Field(
        default_factory=lambda: {
            "architecture": "chatgpt",
            "coding": "cursor",
            "autocomplete": "copilot",
            "research": "gemini",
            "writing": "claude",
        }
    )
    default_fallback: str = "gemini"


class WorkflowStep(BaseModel):
    name: str = ""


class WorkflowDefinition(BaseModel):
    name: str
    description: str = ""
    steps: list[str] = Field(default_factory=list)


class WorkflowConfig(BaseModel):
    workflows: dict[str, WorkflowDefinition] = Field(default_factory=dict)


class StudioAIConfig(BaseModel):
    project_config: ProjectConfig = Field(default_factory=ProjectConfig)
    provider_config: ProviderConfig = Field(default_factory=ProviderConfig)
    workflow_config: WorkflowConfig = Field(default_factory=WorkflowConfig)
    config_dir: Path = Field(default_factory=lambda: Path("config"))


def _read_yaml(file_path: Path) -> dict[str, Any]:
    if not file_path.exists():
        return {}
    try:
        with open(file_path, encoding="utf-8") as f:
            content = yaml.safe_load(f)
            return content if isinstance(content, dict) else {}
    except Exception:
        return {}


def load_config(config_dir: Path | str = "config") -> StudioAIConfig:
    path = Path(config_dir)

    project_data = _read_yaml(path / "project.yaml")
    provider_data = _read_yaml(path / "providers.yaml")
    workflow_data = _read_yaml(path / "workflows.yaml")

    project_cfg = ProjectConfig(**project_data) if project_data else ProjectConfig()
    provider_cfg = ProviderConfig(**provider_data) if provider_data else ProviderConfig()
    workflow_cfg = WorkflowConfig(**workflow_data) if workflow_data else WorkflowConfig()

    return StudioAIConfig(
        project_config=project_cfg,
        provider_config=provider_cfg,
        workflow_config=workflow_cfg,
        config_dir=path.resolve(),
    )
