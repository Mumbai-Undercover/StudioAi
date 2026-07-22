"""
Domain Events Definitions for StudioAI.
"""

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field


class DomainEvent(BaseModel):
    event_type: str
    source: str = "StudioAI"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(default_factory=dict)


class FeatureCreatedEvent(DomainEvent):
    event_type: str = "FeatureCreated"
    feature_id: str
    feature_name: str


class TaskStartedEvent(DomainEvent):
    event_type: str = "TaskStarted"
    task_id: str
    task_title: str


class TaskCompletedEvent(DomainEvent):
    event_type: str = "TaskCompleted"
    task_id: str
    artifacts_count: int


class ArtifactGeneratedEvent(DomainEvent):
    event_type: str = "ArtifactGenerated"
    artifact_id: str
    artifact_type: str
    filepath: str
