"""
StudioAI Artifact Manager with Versioning and SHA-256 Checksum Indexing.
"""

import hashlib
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger

from packages.domain.models import Artifact


def sanitize_filename(name: str) -> str:
    """Sanitize string for safe cross-platform filenames, replacing invalid Windows characters."""
    sanitized = re.sub(r'[\\/:*?"<>|\s]+', "_", name)
    return sanitized.strip("_") or "artifact"


class ArtifactManager:
    """Manages creation, versioning, SHA-256 hashing, storage, and historical retrieval of artifacts."""

    def __init__(self, storage_root: Path | str = ".studioai/artifacts") -> None:
        self.storage_root = Path(storage_root).resolve()
        self.storage_root.mkdir(parents=True, exist_ok=True)
        self._index: dict[str, Artifact] = {}

    def _compute_checksum(self, content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def store_artifact(
        self,
        feature_id: str,
        name: str,
        artifact_type: str,
        content: str,
        extension: str = ".md",
        summary: str = "",
        metadata: dict[str, Any] | None = None,
    ) -> Artifact:
        """Stores a new artifact with SHA-256 checksum and version metadata."""
        checksum = self._compute_checksum(content)
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        safe_name = sanitize_filename(name)
        filename = f"{safe_name}_{timestamp}{extension}"

        feature_dir = self.storage_root / feature_id
        feature_dir.mkdir(parents=True, exist_ok=True)

        target_file = feature_dir / filename
        target_file.write_text(content, encoding="utf-8")

        meta = metadata or {}
        meta["sha256"] = checksum
        meta["version"] = 1

        artifact = Artifact(
            feature_id=feature_id,
            name=name,
            artifact_type=artifact_type,
            filepath=target_file,
            summary=summary or f"{artifact_type} artifact: {name}",
            metadata=meta,
        )

        self._index[artifact.id] = artifact
        logger.info(
            f"ArtifactManager stored artifact '{artifact.name}' [{artifact.artifact_type}] at {target_file}"
        )
        return artifact

    def get_artifact(self, artifact_id: str) -> Artifact | None:
        """Retrieves artifact by ID from memory index."""
        return self._index.get(artifact_id)

    def list_artifacts(self, feature_id: str | None = None) -> list[Artifact]:
        """Lists artifacts, optionally filtered by feature_id."""
        if not feature_id:
            return list(self._index.values())
        return [a for a in self._index.values() if a.feature_id == feature_id]
