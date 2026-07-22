"""
StudioAI Self-Describing Plugin Manifest Engine.
"""

from pathlib import Path

import yaml
from loguru import logger
from pydantic import BaseModel, Field


class PluginManifest(BaseModel):
    name: str
    version: str = "1.0.0"
    description: str = ""
    requires: list[str] = Field(default_factory=list)
    capabilities: list[str] = Field(default_factory=list)


class PluginManifestEngine:
    """Parses, validates, and registers self-describing plugin.yaml manifests."""

    @staticmethod
    def load_manifest(plugin_dir: Path | str) -> PluginManifest | None:
        path = Path(plugin_dir) / "plugin.yaml"
        if not path.exists():
            return None

        try:
            content = yaml.safe_load(path.read_text(encoding="utf-8"))
            if isinstance(content, dict):
                manifest = PluginManifest(**content)
                logger.info(
                    f"PluginManifestEngine: Loaded plugin '{manifest.name}' v{manifest.version}"
                )
                return manifest
        except Exception as e:
            logger.warning(f"PluginManifestEngine failed loading {path}: {e}")

        return None
