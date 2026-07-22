"""
StudioAI Central State Manager.
Single source of truth tracking application state across Features, Tasks, Artifacts, Workflows, and Provider Health.
"""

from typing import Any

from loguru import logger
from pydantic import BaseModel, Field


class ApplicationState(BaseModel):
    project_name: str = "StudioAI"
    active_features: list[dict[str, Any]] = Field(default_factory=list)
    running_tasks: list[dict[str, Any]] = Field(default_factory=list)
    artifacts: list[dict[str, Any]] = Field(default_factory=list)
    current_workflow: str | None = None
    provider_statuses: dict[str, str] = Field(default_factory=dict)


class StateManager:
    """Centralized application state manager providing single source of truth."""

    _instance: "StateManager | None" = None

    def __init__(self) -> None:
        self.state = ApplicationState()

    @classmethod
    def get_instance(cls) -> "StateManager":
        if cls._instance is None:
            cls._instance = StateManager()
        return cls._instance

    def register_feature(self, feature_name: str, goal: str) -> None:
        self.state.active_features.append({"name": feature_name, "goal": goal, "status": "ACTIVE"})
        logger.info(f"StateManager: Registered feature '{feature_name}'")

    def register_artifact(self, artifact_name: str, file_path: str) -> None:
        self.state.artifacts.append({"name": artifact_name, "path": file_path})

    def update_provider_status(self, provider_name: str, status: str) -> None:
        self.state.provider_statuses[provider_name.lower()] = status

    def get_state_summary(self) -> dict[str, Any]:
        return self.state.model_dump()
