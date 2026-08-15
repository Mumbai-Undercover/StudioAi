"""
Base production adapter interface.

Every DCC / 3D / Unreal tool adapter must provide:
  CREATE, STATUS, EXPORT, VALIDATE, ERROR, RETRY
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class AdapterAction(StrEnum):
    CREATE = "CREATE"
    STATUS = "STATUS"
    EXPORT = "EXPORT"
    VALIDATE = "VALIDATE"
    ERROR = "ERROR"
    RETRY = "RETRY"
    IMPORT = "IMPORT"


class AdapterResult(BaseModel):
    """Standard result from any production adapter."""

    success: bool
    action: AdapterAction
    provider: str
    asset_name: str = ""
    output_path: str = ""
    unreal_path: str = ""
    message: str = ""
    error: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseProductionAdapter(ABC):
    """Abstract base for all production tool adapters."""

    provider_name: str = "unknown"

    @abstractmethod
    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        """Start asset creation (3D gen, material, animation, etc.)."""

    @abstractmethod
    def status(self, job_id: str) -> AdapterResult:
        """Poll creation job status."""

    @abstractmethod
    def export(self, asset_name: str, output_format: str = "fbx", **kwargs: Any) -> AdapterResult:
        """Export/download finished asset."""

    @abstractmethod
    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        """Validate asset quality (topology, UV, scale, etc.)."""

    def retry(self, job_id: str) -> AdapterResult:
        """Retry a failed job."""
        return AdapterResult(
            success=False,
            action=AdapterAction.RETRY,
            provider=self.provider_name,
            message=f"Retry not implemented for {self.provider_name}",
        )

    def execute(self, action: AdapterAction, **kwargs: Any) -> AdapterResult:
        """Dispatch to the appropriate adapter method."""
        if action == AdapterAction.CREATE:
            return self.create(kwargs.get("asset_name", ""), kwargs.get("spec", {}))
        if action == AdapterAction.STATUS:
            return self.status(kwargs.get("job_id", ""))
        if action == AdapterAction.EXPORT:
            return self.export(kwargs.get("asset_name", ""), kwargs.get("output_format", "fbx"), **kwargs)
        if action == AdapterAction.VALIDATE:
            return self.validate(kwargs.get("file_path", ""), **kwargs)
        if action == AdapterAction.RETRY:
            return self.retry(kwargs.get("job_id", ""))
        return AdapterResult(
            success=False,
            action=action,
            provider=self.provider_name,
            error=f"Unsupported action: {action}",
        )
