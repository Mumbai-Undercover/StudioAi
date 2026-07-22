"""
Core Domain Models and Entities for StudioAI.
"""

from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class TaskStatus(StrEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class FeatureStatus(StrEnum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    REVIEW = "REVIEW"
    MERGED = "MERGED"
    ARCHIVED = "ARCHIVED"


class Artifact(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    feature_id: str
    name: str
    artifact_type: str  # RFC, Code, Diagram, Test, Review
    filepath: Path
    summary: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    feature_id: str
    title: str
    description: str = ""
    workflow_name: str = ""
    assigned_agent: str = "Architect"
    status: TaskStatus = TaskStatus.PENDING
    logs: list[str] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Feature(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    git_branch: str = ""
    status: FeatureStatus = FeatureStatus.DRAFT
    owner: str = "Developer"
    tasks: list[Task] = Field(default_factory=list)
    artifacts: list[Artifact] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Project(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str = "Mumbai Undercover"
    engine: str = "Unreal Engine 5.8"
    game_repo: Path = Field(default_factory=lambda: Path("../MumbaiUndercover"))
    docs_repo: Path = Field(default_factory=lambda: Path("../docs"))
    features: list[Feature] = Field(default_factory=list)


class WorkflowStepSpec(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    tool_required: str | None = None
    prompt_template: str | None = None


class Workflow(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    description: str = ""
    steps: list[WorkflowStepSpec] = Field(default_factory=list)


class AgentSpec(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    role: str  # Architect, Coder, Reviewer, Researcher, Writer
    system_prompt: str
    capability_requirements: list[str] = Field(default_factory=list)


class ToolSpec(BaseModel):
    name: str
    description: str
    capabilities: list[str] = Field(default_factory=list)


class Event(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    source: str = "System"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
