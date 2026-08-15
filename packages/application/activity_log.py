"""
Live Activity Log — persistent production activity feed.

Spec section 47: GENERATING, PROCESSING, IMPORTING, COMPILING, TESTING, VERIFYING
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

ACTIVITY_LOG_PATH = Path(".studioai/activity_log.json")
MAX_ENTRIES = 500


class ActivityType(StrEnum):
    GENERATING = "GENERATING"
    PROCESSING = "PROCESSING"
    IMPORTING = "IMPORTING"
    COMPILING = "COMPILING"
    TESTING = "TESTING"
    VERIFYING = "VERIFYING"
    FAILED = "FAILED"
    SUCCESS = "SUCCESS"
    INFO = "INFO"


class ActivityEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).strftime("%H:%M:%S"))
    activity_type: ActivityType = ActivityType.INFO
    message: str
    asset_name: str = ""
    feature_name: str = ""
    error: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActivityLog:
    """Append-only production activity log."""

    def __init__(self, path: Path | str = ACTIVITY_LOG_PATH) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _save(self, entries: list[dict]) -> None:
        self.path.write_text(json.dumps(entries[-MAX_ENTRIES:], indent=2), encoding="utf-8")

    def log(
        self,
        message: str,
        activity_type: ActivityType = ActivityType.INFO,
        asset_name: str = "",
        feature_name: str = "",
        error: str = "",
        **metadata: Any,
    ) -> ActivityEntry:
        entry = ActivityEntry(
            activity_type=activity_type,
            message=message,
            asset_name=asset_name,
            feature_name=feature_name,
            error=error,
            metadata=metadata,
        )
        entries = self._load()
        entries.append(entry.model_dump())
        self._save(entries)
        return entry

    def recent(self, limit: int = 20) -> list[ActivityEntry]:
        entries = self._load()
        return [ActivityEntry(**e) for e in entries[-limit:]][::-1]

    def log_import(self, asset_name: str, path: str) -> None:
        self.log(f"Imported {asset_name}", ActivityType.IMPORTING, asset_name=asset_name, path=path)

    def log_unreal_create(self, asset_name: str, unreal_path: str) -> None:
        self.log(f"Created {asset_name} in Unreal", ActivityType.SUCCESS, asset_name=asset_name, unreal_path=unreal_path)

    def log_failure(self, asset_name: str, cause: str, suggested_fix: str = "") -> None:
        self.log(
            f"FAILED: {asset_name} — {cause}",
            ActivityType.FAILED,
            asset_name=asset_name,
            error=cause,
            suggested_fix=suggested_fix,
        )
