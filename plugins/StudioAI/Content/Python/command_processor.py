"""
StudioAI Unreal Command Processor — polls command queue and executes in Editor.

Run from Unreal Editor Python console or via init_unreal.py on startup.
StudioAI must NOT fabricate .uasset files — this module creates them in UE.
"""

from __future__ import annotations

import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path


def _studioai_root() -> Path:
    env = os.environ.get("STUDIOAI_ROOT")
    if env:
        return Path(env)
    here = Path(__file__).resolve()
    candidate = here.parents[4] if len(here.parents) > 4 else here.parents[3]
    if (candidate / "config" / "project.yaml").exists() or (candidate / ".studioai").exists():
        return candidate
    return Path.cwd()


STUDIOAI_ROOT = _studioai_root()
COMMANDS_DIR = STUDIOAI_ROOT / ".studioai" / "unreal_commands"
RESULTS_DIR = STUDIOAI_ROOT / ".studioai" / "unreal_results"
ARCHIVE_DIR = COMMANDS_DIR / "archive"
HEARTBEAT_PATH = STUDIOAI_ROOT / ".studioai" / "unreal_editor_heartbeat.json"
POLL_INTERVAL_SEC = 2.0


def _ensure_dirs() -> None:
    COMMANDS_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    HEARTBEAT_PATH.parent.mkdir(parents=True, exist_ok=True)


def write_heartbeat(extra: dict | None = None) -> None:
    """Write editor heartbeat so StudioAI knows UE plugin is alive."""
    _ensure_dirs()
    payload = {
        "timestamp": datetime.now(UTC).isoformat(),
        "timestamp_unix": time.time(),
        "pid": os.getpid(),
        "plugin": "StudioAI",
        "engine_version": _engine_version(),
        "project_path": _project_path(),
        "current_map": _current_map(),
    }
    if extra:
        payload.update(extra)
    HEARTBEAT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _engine_version() -> str:
    try:
        import unreal  # noqa: PLC0415

        return unreal.SystemLibrary.get_engine_version()
    except Exception:
        return "Unknown"


def _project_path() -> str:
    try:
        import unreal  # noqa: PLC0415

        project_dir = unreal.SystemLibrary.get_project_directory()
        if project_dir:
            for p in Path(project_dir).glob("*.uproject"):
                return str(p)
        return project_dir or ""
    except Exception:
        return ""


def _current_map() -> str:
    try:
        import unreal  # noqa: PLC0415

        world = unreal.EditorLevelLibrary.get_editor_world()
        if world:
            return world.get_path_name()
    except Exception:
        pass
    return "Unknown"


def list_pending_commands() -> list[Path]:
    _ensure_dirs()
    return sorted(COMMANDS_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime)


def write_result(command_id: str, payload: dict) -> Path:
    _ensure_dirs()
    out = RESULTS_DIR / f"{command_id}.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def archive_command(path: Path) -> None:
    _ensure_dirs()
    target = ARCHIVE_DIR / path.name
    if path.exists():
        path.replace(target)


def _split_content_path(content_path: str) -> tuple[str, str]:
    """Split /Game/Folder/AssetName → (/Game/Folder, AssetName)."""
    path = content_path.strip()
    if not path.startswith("/Game/"):
        path = f"/Game/{path.lstrip('/')}"
    parts = [p for p in path.split("/") if p]
    if len(parts) <= 1:
        return "/Game", parts[0] if parts else "NewAsset"
    asset_name = parts[-1]
    package_path = "/" + "/".join(parts[:-1])
    return package_path, asset_name


def _load_parent_class(parent_class: str):
    import unreal  # noqa: PLC0415

    mapping = {
        "Actor": "/Script/Engine.Actor",
        "Pawn": "/Script/Engine.Pawn",
        "Character": "/Script/Engine.Character",
        "AIController": "/Script/AIModule.AIController",
        "PlayerController": "/Script/Engine.PlayerController",
        "GameModeBase": "/Script/Engine.GameModeBase",
        "UserWidget": "/Script/UMG.UserWidget",
        "DataAsset": "/Script/Engine.DataAsset",
    }
    class_path = mapping.get(parent_class, parent_class)
    if not class_path.startswith("/Script/"):
        class_path = f"/Script/Engine.{parent_class}"
    loaded = unreal.load_class(None, class_path)
    if loaded:
        return loaded
    return unreal.Actor


def _verify_asset_on_disk(content_path: str) -> tuple[bool, str]:
    """Verify .uasset exists via EditorAssetLibrary."""
    import unreal  # noqa: PLC0415

    package_path, asset_name = _split_content_path(content_path)
    full_object_path = f"{package_path}.{asset_name}"
    if unreal.EditorAssetLibrary.does_asset_exist(full_object_path):
        return True, full_object_path
    project_dir = Path(unreal.SystemLibrary.get_project_directory())
    rel = content_path.replace("/Game/", "").replace(".", "/")
    for ext in (".uasset", ".umap"):
        candidate = project_dir / "Content" / f"{rel}{ext}"
        if candidate.exists():
            return True, str(candidate)
    return False, full_object_path


def _create_unreal_asset(data: dict) -> dict:
    import unreal  # noqa: PLC0415

    content_path = data.get("content_path", "")
    asset_type = (data.get("asset_type") or "Blueprint").upper()
    parent_class = data.get("parent_class", "Actor")
    asset_name = data.get("asset_name", "")
    package_path, default_name = _split_content_path(content_path or f"/Game/{asset_name}")
    dest_name = asset_name or default_name

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    created = None

    if asset_type in ("BLUEPRINT", "BP"):
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("ParentClass", _load_parent_class(parent_class))
        created = asset_tools.create_asset(dest_name, package_path, unreal.Blueprint, factory)
    elif asset_type in ("AI_CONTROLLER", "AICONTROLLER"):
        # AI Controllers are Blueprints with AIController parent — explicit branch avoids
        # the name-based heuristic in the old code that could pick the wrong parent class.
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("ParentClass", _load_parent_class("AIController"))
        created = asset_tools.create_asset(dest_name, package_path, unreal.Blueprint, factory)
    elif asset_type in ("MATERIAL", "M"):
        factory = unreal.MaterialFactoryNew()
        created = asset_tools.create_asset(dest_name, package_path, unreal.Material, factory)
    elif asset_type in ("MATERIAL_INSTANCE", "MI"):
        factory = unreal.MaterialInstanceConstantFactoryNew()
        created = asset_tools.create_asset(dest_name, package_path, unreal.MaterialInstanceConstant, factory)
    elif asset_type in ("DATA_ASSET",):
        factory = unreal.DataAssetFactory()
        factory.set_editor_property("DataAssetClass", _load_parent_class(parent_class))
        created = asset_tools.create_asset(dest_name, package_path, unreal.DataAsset, factory)
    elif asset_type in ("WIDGET", "UMG"):
        factory = unreal.WidgetBlueprintFactory()
        created = asset_tools.create_asset(dest_name, package_path, unreal.WidgetBlueprint, factory)
    elif asset_type in ("BEHAVIOR_TREE", "BT"):
        factory = unreal.BehaviorTreeFactory()
        created = asset_tools.create_asset(dest_name, package_path, unreal.BehaviorTree, factory)
    elif asset_type in ("BLACKBOARD", "BB"):
        factory = unreal.BlackboardDataFactory()
        created = asset_tools.create_asset(dest_name, package_path, unreal.BlackboardData, factory)
    else:
        factory = unreal.BlueprintFactory()
        factory.set_editor_property("ParentClass", _load_parent_class(parent_class))
        created = asset_tools.create_asset(dest_name, package_path, unreal.Blueprint, factory)

    if not created:
        return {
            "success": False,
            "error": f"AssetTools.create_asset failed for {package_path}/{dest_name}",
            "asset_created": False,
        }

    unreal.EditorAssetLibrary.save_loaded_asset(created)
    full_path = f"{package_path}.{dest_name}"
    verified, verify_path = _verify_asset_on_disk(full_path)

    return {
        "success": verified,
        "content_path": full_path,
        "unreal_path": full_path,
        "asset_created": verified,
        "message": f"Created {full_path}" if verified else f"Save failed for {full_path}",
        "verify_path": verify_path,
    }


def _import_unreal_asset(data: dict) -> dict:
    import unreal  # noqa: PLC0415

    source_path = data.get("source_path", "")
    content_path = data.get("content_path", "")
    asset_type = (data.get("asset_type") or "StaticMesh").upper()

    if not source_path or not Path(source_path).exists():
        return {
            "success": False,
            "error": f"Source file not found: {source_path}",
            "asset_created": False,
        }

    package_path, dest_name = _split_content_path(content_path)
    task = unreal.AssetImportTask()
    task.filename = str(Path(source_path).resolve())
    task.destination_path = package_path
    task.destination_name = dest_name
    task.automated = True
    task.save = True
    task.replace_existing = True

    if asset_type in ("STATIC_MESH", "STATICMESH", "SM"):
        options = unreal.FbxImportUI()
        options.set_editor_property("import_as_skeletal", False)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
        task.options = options
    elif asset_type in ("SKELETAL_MESH", "SKELETALMESH", "SK"):
        options = unreal.FbxImportUI()
        options.set_editor_property("import_as_skeletal", True)
        options.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_SKELETAL_MESH)
        task.options = options

    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_tools.import_asset_tasks([task])

    imported = task.imported_object_paths
    full_path = imported[0] if imported else f"{package_path}.{dest_name}"
    verified, verify_path = _verify_asset_on_disk(full_path)

    return {
        "success": verified,
        "content_path": full_path,
        "unreal_path": full_path,
        "source_path": source_path,
        "asset_created": verified,
        "message": f"Imported {source_path} → {full_path}" if verified else "Import finished but asset not verified",
        "verify_path": verify_path,
        "imported_paths": imported,
    }


def _compile_blueprint(data: dict) -> dict:
    import unreal  # noqa: PLC0415

    content_path = data.get("content_path", "")
    package_path, asset_name = _split_content_path(content_path)
    full_path = f"{package_path}.{asset_name}"
    if not unreal.EditorAssetLibrary.does_asset_exist(full_path):
        return {"success": False, "error": f"Blueprint not found: {full_path}", "asset_created": False}

    asset = unreal.EditorAssetLibrary.load_asset(full_path)
    if not asset:
        return {"success": False, "error": f"Failed to load: {full_path}", "asset_created": False}

    try:
        unreal.BlueprintEditorLibrary.compile_blueprint(asset)
        unreal.EditorAssetLibrary.save_loaded_asset(asset)
        return {"success": True, "content_path": full_path, "asset_created": True, "message": f"Compiled {full_path}"}
    except Exception as exc:
        return {"success": False, "error": str(exc), "asset_created": False}


def process_command(path: Path) -> dict:
    """Execute a single bridge command inside Unreal Editor."""
    data = json.loads(path.read_text(encoding="utf-8"))
    command_id = data.get("id", path.stem)
    action = data.get("action", "")
    content_path = data.get("content_path", "")

    try:
        import unreal  # noqa: PLC0415

        unreal.log(f"StudioAI: processing {action} → {content_path}")

        if action in (
            "CREATE_ASSET", "CREATE_BLUEPRINT", "CREATE_MATERIAL", "CREATE_MATERIAL_INSTANCE",
            "CREATE_DATA_ASSET", "CREATE_DATA_TABLE", "CREATE_ANIMATION_BLUEPRINT",
            "CREATE_BEHAVIOR_TREE", "CREATE_BLACKBOARD", "CREATE_WIDGET", "CREATE_LEVEL",
        ):
            result = _create_unreal_asset(data)
        elif action == "IMPORT_ASSET":
            result = _import_unreal_asset(data)
        elif action in ("COMPILE_BLUEPRINT", "COMPILE"):
            result = _compile_blueprint(data)
        elif action == "SAVE":
            unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
            result = {"success": True, "message": "Saved dirty packages", "asset_created": False}
        else:
            result = {
                "success": False,
                "error": f"Action not implemented in UE plugin yet: {action}",
                "asset_created": False,
            }

        result["command_id"] = command_id
        result["action"] = action

    except ImportError:
        result = {
            "success": False,
            "command_id": command_id,
            "action": action,
            "error": "unreal module not available — run inside Unreal Editor",
            "asset_created": False,
        }
    except Exception as exc:
        result = {
            "success": False,
            "command_id": command_id,
            "action": action,
            "error": str(exc),
            "asset_created": False,
        }

    write_result(command_id, result)
    archive_command(path)
    write_heartbeat({"last_command": action, "last_command_success": result.get("success", False)})
    return result


def poll_once() -> list[dict]:
    """Process all pending commands once."""
    write_heartbeat()
    results = []
    for path in list_pending_commands():
        results.append(process_command(path))
    return results


def poll_loop(max_iterations: int = 0) -> None:
    """Deprecated — blocks calling thread. Use start_main_thread_poll in Editor."""
    poll_once()


_POLL_HANDLE = None
_POLL_ELAPSED = 0.0
_POLL_INTERVAL = POLL_INTERVAL_SEC
_COMMANDS_PER_TICK = 4


def _poll_tick(delta_time: float) -> None:
    global _POLL_ELAPSED
    _POLL_ELAPSED += delta_time
    if _POLL_ELAPSED < _POLL_INTERVAL:
        return
    _POLL_ELAPSED = 0.0
    try:
        write_heartbeat()
        for path in list_pending_commands()[:_COMMANDS_PER_TICK]:
            process_command(path)
    except Exception as exc:
        try:
            import unreal
            unreal.log_error(f"StudioAI: poll tick error: {exc}")
        except ImportError:
            pass


def start_main_thread_poll(interval_seconds: float = POLL_INTERVAL_SEC) -> None:
    global _POLL_HANDLE, _POLL_INTERVAL
    import unreal
    if _POLL_HANDLE is not None:
        return
    _POLL_INTERVAL = interval_seconds
    _ensure_dirs()
    write_heartbeat()
    _POLL_HANDLE = unreal.register_slate_post_tick_callback(_poll_tick)
    unreal.log(
        f"StudioAI: main-thread poll loop started "
        f"(every {_POLL_INTERVAL}s, max {_COMMANDS_PER_TICK} cmds/tick)"
    )


if __name__ == "__main__":
    poll_once()
