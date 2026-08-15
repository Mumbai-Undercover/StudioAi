"""
Backup / Safety — create checkpoint before major automated changes.

Spec section 43: backup before major changes, support rollback.
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger

BACKUP_ROOT = Path(".studioai/backups")


class BackupManager:
    """Creates recoverable checkpoints of StudioAI state."""

    def __init__(self, root: Path | str = BACKUP_ROOT) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def create_checkpoint(self, label: str = "auto") -> Path:
        """Backup critical StudioAI state files."""
        ts = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        dest = self.root / f"{ts}_{label}"
        dest.mkdir(parents=True)

        sources = [
            Path(".studioai/production_roadmap.json"),
            Path(".studioai/manifests"),
            Path(".studioai/asset_registry.json"),
            Path(".studioai/activity_log.json"),
        ]

        manifest: dict[str, Any] = {"label": label, "timestamp": ts, "files": []}
        for src in sources:
            if src.is_file():
                shutil.copy2(src, dest / src.name)
                manifest["files"].append(str(src))
            elif src.is_dir():
                shutil.copytree(src, dest / src.name, dirs_exist_ok=True)
                manifest["files"].append(str(src))

        (dest / "backup_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        logger.info(f"BackupManager: checkpoint created at {dest}")
        return dest

    def list_checkpoints(self) -> list[dict[str, str]]:
        if not self.root.exists():
            return []
        return [
            {"path": str(p), "name": p.name}
            for p in sorted(self.root.iterdir(), reverse=True)
            if p.is_dir()
        ][:20]

    def restore_checkpoint(self, checkpoint_path: Path | str) -> bool:
        """Restore manifests and roadmap from checkpoint."""
        cp = Path(checkpoint_path)
        if not cp.exists():
            return False
        for name in ("production_roadmap.json", "manifests", "asset_registry.json"):
            src = cp / name
            dest = Path(".studioai") / name
            if src.is_file():
                shutil.copy2(src, dest)
            elif src.is_dir():
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(src, dest)
        logger.info(f"BackupManager: restored from {cp}")
        return True
