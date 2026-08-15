"""
Unreal Automation Bridge — StudioAI ↔ Unreal Editor command layer.

StudioAI must NOT fabricate .uasset files. This bridge queues commands
for the Unreal Editor Python plugin to execute and reports results.
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from uuid import uuid4

from loguru import logger
from pydantic import BaseModel, Field


class UnrealCommandType(StrEnum):
    IMPORT_ASSET = "IMPORT_ASSET"
    CREATE_ASSET = "CREATE_ASSET"
    CREATE_BLUEPRINT = "CREATE_BLUEPRINT"
    CREATE_MATERIAL = "CREATE_MATERIAL"
    CREATE_MATERIAL_INSTANCE = "CREATE_MATERIAL_INSTANCE"
    CREATE_DATA_ASSET = "CREATE_DATA_ASSET"
    CREATE_DATA_TABLE = "CREATE_DATA_TABLE"
    CREATE_ANIMATION_BLUEPRINT = "CREATE_ANIMATION_BLUEPRINT"
    CREATE_BEHAVIOR_TREE = "CREATE_BEHAVIOR_TREE"
    CREATE_BLACKBOARD = "CREATE_BLACKBOARD"
    CREATE_WIDGET = "CREATE_WIDGET"
    CREATE_LEVEL = "CREATE_LEVEL"
    SPAWN_ACTOR = "SPAWN_ACTOR"
    SET_PROPERTY = "SET_PROPERTY"
    COMPILE_BLUEPRINT = "COMPILE_BLUEPRINT"
    COMPILE = "COMPILE"
    SAVE = "SAVE"
    BUILD = "BUILD"
    RUN_TEST = "RUN_TEST"
    SCREENSHOT = "SCREENSHOT"


class UnrealCommand(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    action: UnrealCommandType
    asset_name: str = ""
    content_path: str = ""
    source_path: str = ""
    asset_type: str = ""
    parent_class: str = "Actor"
    properties: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    status: str = "PENDING"
    result: dict[str, Any] = Field(default_factory=dict)
    error: str = ""


class UnrealAutomationBridge:
    """
    Command queue bridge between StudioAI and Unreal Editor.

    Commands are written to .studioai/unreal_commands/ and results
    are read from .studioai/unreal_results/.
    """

    def __init__(
        self,
        game_root: Path | str | None = None,
        command_dir: Path | str = ".studioai/unreal_commands",
        result_dir: Path | str = ".studioai/unreal_results",
    ) -> None:
        self.game_root = Path(game_root) if game_root else Path(r"L:\MumbaiUndercover\MumbaiUndercover")
        self.command_dir = Path(command_dir)
        self.result_dir = Path(result_dir)
        self.command_dir.mkdir(parents=True, exist_ok=True)
        self.result_dir.mkdir(parents=True, exist_ok=True)

    def submit(self, command: UnrealCommand) -> UnrealCommand:
        """Queue a command, deduplicating pending action+content_path."""
        existing = self.find_pending(command.action.value, command.content_path, command.asset_name)
        if existing:
            logger.info(
                f"UnrealBridge: reusing pending {command.action} for '{command.asset_name}' "
                f"(id={existing.id})"
            )
            return existing

        path = self.command_dir / f"{command.id}.json"
        path.write_text(command.model_dump_json(indent=2), encoding="utf-8")
        logger.info(f"UnrealBridge: queued {command.action} for '{command.asset_name}'")
        return command

    def find_pending(
        self,
        action: str,
        content_path: str = "",
        asset_name: str = "",
    ) -> UnrealCommand | None:
        """Find an existing pending command matching action and target."""
        for cmd in self.list_pending():
            if cmd.action.value != action:
                continue
            if content_path and cmd.content_path == content_path:
                return cmd
            if asset_name and cmd.asset_name == asset_name and not content_path:
                return cmd
        return None

    def queue_stats(self) -> dict[str, Any]:
        """Summarize pending command queue."""
        pending = self.list_pending()
        by_action: dict[str, int] = {}
        by_path: dict[str, UnrealCommand] = {}
        duplicates = 0
        for cmd in pending:
            by_action[cmd.action.value] = by_action.get(cmd.action.value, 0) + 1
            key = f"{cmd.action.value}|{cmd.content_path}|{cmd.asset_name}"
            if key in by_path:
                duplicates += 1
            else:
                by_path[key] = cmd
        return {
            "total_pending": len(pending),
            "unique_pending": len(by_path),
            "duplicate_count": duplicates,
            "by_action": by_action,
            "editor_required": True,
            "message": (
                f"{len(by_path)} unique commands await Unreal Editor. "
                "Open Mumbai Undercover in UE with the StudioAI plugin loaded."
            ),
        }

    def dedupe_queue(self, archive: bool = True) -> dict[str, Any]:
        """
        Remove duplicate pending commands, keeping the newest per action+path.
        Optionally archives removed files to .studioai/unreal_commands/archive/
        """
        pending_files = sorted(self.command_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
        seen: dict[str, Path] = {}
        removed = 0
        archive_dir = self.command_dir / "archive"
        if archive:
            archive_dir.mkdir(parents=True, exist_ok=True)

        for path in pending_files:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if data.get("status", "PENDING") != "PENDING":
                continue
            key = f"{data.get('action')}|{data.get('content_path')}|{data.get('asset_name')}"
            if key in seen:
                if archive:
                    dest = archive_dir / path.name
                    if dest.exists():
                        dest = archive_dir / f"{path.stem}_{removed}{path.suffix}"
                    path.rename(dest)
                else:
                    path.unlink(missing_ok=True)
                removed += 1
            else:
                seen[key] = path

        stats = self.queue_stats()
        logger.info(f"UnrealBridge: deduped queue — removed {removed} duplicates, {stats['unique_pending']} remain")
        return {"removed_duplicates": removed, **stats}

    def archive_all_pending(self, label: str = "manual") -> dict[str, Any]:
        """Move all pending commands to archive (use before re-generating cleanly)."""
        from datetime import UTC, datetime

        archive_dir = self.command_dir / "archive" / f"{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}_{label}"
        archive_dir.mkdir(parents=True, exist_ok=True)
        moved = 0
        for path in list(self.command_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if data.get("status", "PENDING") == "PENDING":
                path.rename(archive_dir / path.name)
                moved += 1
        return {"archived": moved, "archive_dir": str(archive_dir), **self.queue_stats()}

    @staticmethod
    def _source_is_importable(source_path: str, repo_root: Path | None = None) -> tuple[bool, str, str]:
        """Return (ok, absolute_path, error_message)."""
        if not source_path or not str(source_path).strip():
            return False, "", "Source path missing"
        path = Path(source_path)
        if not path.is_absolute() and repo_root:
            path = repo_root / path
        if not path.exists():
            return False, str(path), f"Source file not found: {path}"
        if path.stat().st_size < 64:
            return False, str(path), f"Source file too small: {path.name}"
        try:
            head = path.read_bytes()[:32]
            if head.startswith(b"#") or head.startswith(b"//"):
                return False, str(path), f"Mock stub file, not a real asset: {path.name}"
        except OSError as exc:
            return False, str(path), str(exc)
        return True, str(path.resolve()), ""

    def archive_invalid_imports(self) -> dict[str, Any]:
        """Archive IMPORT_ASSET commands whose source file is missing or a mock stub."""
        from packages.core.config import load_dotenv_file

        load_dotenv_file(override=True)
        repo = Path(__file__).resolve().parents[3]
        archive_dir = self.command_dir / "archive" / "invalid_imports"
        archive_dir.mkdir(parents=True, exist_ok=True)
        archived: list[str] = []
        for path in list(self.command_dir.glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            if data.get("status", "PENDING") != "PENDING":
                continue
            if data.get("action") != UnrealCommandType.IMPORT_ASSET.value:
                continue
            ok, _, err = self._source_is_importable(data.get("source_path", ""), repo)
            if ok:
                continue
            data["status"] = "ARCHIVED"
            data["error"] = err
            dest = archive_dir / path.name
            dest.write_text(json.dumps(data, indent=2), encoding="utf-8")
            path.unlink(missing_ok=True)
            archived.append(data.get("asset_name", path.stem))
        stats = self.queue_stats()
        return {"archived_invalid_imports": len(archived), "assets": archived[:20], **stats}
        """Poll for command result with timeout."""
        deadline = time.time() + timeout_seconds
        while time.time() < deadline:
            result_path = self.result_dir / f"{command_id}.json"
            if result_path.exists():
                data = json.loads(result_path.read_text(encoding="utf-8"))
                return UnrealCommand(**data)
            time.sleep(0.5)
        return None

    def import_asset(self, source_path: str, content_path: str, asset_type: str = "StaticMesh") -> UnrealCommand:
        cmd = UnrealCommand(
            action=UnrealCommandType.IMPORT_ASSET,
            asset_name=Path(source_path).stem,
            source_path=source_path,
            content_path=content_path,
            asset_type=asset_type,
        )
        return self.submit(cmd)

    def create_blueprint(self, name: str, content_path: str, parent_class: str = "Actor") -> UnrealCommand:
        cmd = UnrealCommand(
            action=UnrealCommandType.CREATE_BLUEPRINT,
            asset_name=name,
            content_path=content_path,
            parent_class=parent_class,
        )
        return self.submit(cmd)

    def create_material(self, name: str, content_path: str) -> UnrealCommand:
        cmd = UnrealCommand(
            action=UnrealCommandType.CREATE_MATERIAL,
            asset_name=name,
            content_path=content_path,
        )
        return self.submit(cmd)

    def create_data_asset(self, name: str, content_path: str, parent_class: str = "PrimaryDataAsset") -> UnrealCommand:
        cmd = UnrealCommand(
            action=UnrealCommandType.CREATE_DATA_ASSET,
            asset_name=name,
            content_path=content_path,
            parent_class=parent_class,
        )
        return self.submit(cmd)

    def create_widget(self, name: str, content_path: str) -> UnrealCommand:
        return self.submit(UnrealCommand(
            action=UnrealCommandType.CREATE_WIDGET,
            asset_name=name,
            content_path=content_path,
            parent_class="UserWidget",
        ))

    def create_data_table(self, name: str, content_path: str, row_struct: str = "TableRowBase") -> UnrealCommand:
        return self.submit(UnrealCommand(
            action=UnrealCommandType.CREATE_DATA_TABLE,
            asset_name=name,
            content_path=content_path,
            properties={"row_struct": row_struct},
        ))

    def create_behavior_tree(self, name: str, content_path: str) -> UnrealCommand:
        return self.submit(UnrealCommand(
            action=UnrealCommandType.CREATE_BEHAVIOR_TREE,
            asset_name=name,
            content_path=content_path,
        ))

    def spawn_actor(self, blueprint_path: str, location: dict[str, float], level_path: str = "") -> UnrealCommand:
        return self.submit(UnrealCommand(
            action=UnrealCommandType.SPAWN_ACTOR,
            content_path=blueprint_path,
            properties={"location": location, "level_path": level_path},
        ))

    def take_screenshot(self, filename: str = "studioai_verify.png") -> UnrealCommand:
        return self.submit(UnrealCommand(
            action=UnrealCommandType.SCREENSHOT,
            asset_name=filename,
            properties={"output_dir": str(self.game_root / "Saved" / "Screenshots")},
        ))

    def compile_blueprints(self) -> UnrealCommand:
        return self.submit(UnrealCommand(action=UnrealCommandType.COMPILE_BLUEPRINT, asset_name="AllBlueprints"))

    def create_level(self, name: str, content_path: str) -> UnrealCommand:
        cmd = UnrealCommand(
            action=UnrealCommandType.CREATE_LEVEL,
            asset_name=name,
            content_path=content_path,
        )
        return self.submit(cmd)

    def compile_project(self) -> UnrealCommand:
        return self.submit(UnrealCommand(action=UnrealCommandType.COMPILE, asset_name="Project"))

    def save_all(self) -> UnrealCommand:
        return self.submit(UnrealCommand(action=UnrealCommandType.SAVE, asset_name="All"))

    def run_test(self, test_name: str) -> UnrealCommand:
        return self.submit(UnrealCommand(action=UnrealCommandType.RUN_TEST, asset_name=test_name))

    def list_pending(self) -> list[UnrealCommand]:
        cmds: list[UnrealCommand] = []
        for f in sorted(self.command_dir.glob("*.json")):
            data = json.loads(f.read_text(encoding="utf-8"))
            if data.get("status", "PENDING") == "PENDING":
                cmds.append(UnrealCommand(**data))
        return cmds

    def list_completed(self) -> list[UnrealCommand]:
        cmds: list[UnrealCommand] = []
        for f in sorted(self.result_dir.glob("*.json")):
            data = json.loads(f.read_text(encoding="utf-8"))
            cmds.append(UnrealCommand(**data))
        return cmds

    def process_command_simulated(self, command_id: str) -> UnrealCommand:
        """Simulate Unreal Editor processing (for testing without UE running)."""
        cmd_path = self.command_dir / f"{command_id}.json"
        if not cmd_path.exists():
            raise FileNotFoundError(f"Command not found: {command_id}")

        data = json.loads(cmd_path.read_text(encoding="utf-8"))
        cmd = UnrealCommand(**data)
        cmd.status = "COMPLETED"
        cmd.result = {
            "success": True,
            "unreal_path": cmd.content_path,
            "message": f"Simulated {cmd.action} for {cmd.asset_name}",
            "simulated": True,
        }

        result_path = self.result_dir / f"{command_id}.json"
        result_path.write_text(cmd.model_dump_json(indent=2), encoding="utf-8")
        cmd_path.unlink(missing_ok=True)
        return cmd
