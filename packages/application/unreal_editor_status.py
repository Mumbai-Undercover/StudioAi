"""
Unreal Editor connection status — reads heartbeat written by the UE plugin.

StudioAI must not report Unreal as online unless the editor plugin is alive.
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

STALE_SECONDS = 15.0


def _studioai_root() -> Path:
    env = os.environ.get("STUDIOAI_ROOT")
    if env:
        return Path(env)
    cwd = Path.cwd()
    if (cwd / ".studioai").exists():
        return cwd
    repo = Path(__file__).resolve().parents[2]
    if (repo / ".studioai").exists() or (repo / "config" / "project.yaml").exists():
        return repo
    return cwd


def heartbeat_path() -> Path:
    return _studioai_root() / ".studioai" / "unreal_editor_heartbeat.json"


def read_heartbeat() -> dict[str, Any] | None:
    path = heartbeat_path()
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def editor_connected(max_age_sec: float = STALE_SECONDS) -> bool:
    hb = read_heartbeat()
    if not hb:
        return False
    ts = hb.get("timestamp_unix", 0)
    return (time.time() - float(ts)) <= max_age_sec


def get_editor_status(game_root: Path | str | None = None) -> dict[str, Any]:
    from packages.integrations.unreal.bridge import UnrealAutomationBridge

    hb = read_heartbeat()
    connected = editor_connected()
    bridge = UnrealAutomationBridge(game_root)
    queue = bridge.queue_stats()
    last_result = _last_command_result(bridge.result_dir)

    project_path = hb.get("project_path") if hb else ""
    if not project_path and game_root:
        root = Path(game_root)
        if root.suffix == ".uproject":
            project_path = str(root)
        elif root.is_dir():
            candidates = list(root.glob("*.uproject"))
            if candidates:
                project_path = str(candidates[0])

    return {
        "mode": os.environ.get("STUDIOAI_MODE", "production"),
        "editor": {
            "connected": connected,
            "status": "CONNECTED" if connected else "DISCONNECTED",
            "version": hb.get("engine_version", "Unknown") if hb else "Unknown",
            "project": project_path or "Unknown",
            "pid": hb.get("pid") if hb else None,
            "current_map": hb.get("current_map", "Unknown") if hb else "Unknown",
            "plugin": "CONNECTED" if connected else "NOT RESPONDING",
            "last_heartbeat": hb.get("timestamp") if hb else None,
            "last_heartbeat_age_sec": round(time.time() - float(hb.get("timestamp_unix", 0)), 1) if hb else None,
        },
        "command_queue": {
            "unique_pending": queue.get("unique_pending", 0),
            "total_pending": queue.get("total_pending", 0),
            "duplicate_count": queue.get("duplicate_count", 0),
        },
        "last_command": last_result,
        "actions": {
            "open_unreal": "/api/v3/unreal/open-project",
            "retry_connection": "Open Unreal Editor with StudioAI plugin enabled",
        },
        "disconnected_reason": None if connected else "StudioAI plugin not responding — open Unreal Editor",
    }


def _last_command_result(result_dir: Path) -> dict[str, Any] | None:
    if not result_dir.exists():
        return None
    files = sorted(result_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        return None
    try:
        data = json.loads(files[0].read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return {
        "command_id": data.get("command_id", files[0].stem),
        "action": data.get("action"),
        "success": data.get("success"),
        "content_path": data.get("content_path"),
        "asset_created": data.get("asset_created", False),
        "message": data.get("message") or data.get("error"),
        "finished_at": datetime.fromtimestamp(files[0].stat().st_mtime, tz=UTC).isoformat(),
    }
