"""
Workspace Hash Cache for Incremental Knowledge Scanning.
"""

import hashlib
import json
from pathlib import Path

from loguru import logger


class WorkspaceHashCache:
    """Caches workspace file MD5 hashes to enable fast incremental scanning."""

    def __init__(self, cache_file: Path | str = ".studioai/workspace_cache.json") -> None:
        self.cache_file = Path(cache_file).resolve()
        self._cache: dict[str, str] = {}
        self._load_cache()

    def _load_cache(self) -> None:
        if self.cache_file.exists():
            try:
                self._cache = json.loads(self.cache_file.read_text(encoding="utf-8"))
            except Exception as e:
                logger.warning(f"WorkspaceHashCache failed loading cache file: {e}")
                self._cache = {}

    def save_cache(self) -> None:
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.cache_file.write_text(json.dumps(self._cache, indent=2), encoding="utf-8")
        except Exception as e:
            logger.error(f"WorkspaceHashCache failed saving cache: {e}")

    def compute_hash(self, file_path: Path) -> str:
        """Computes SHA-256 hash of a file's contents."""
        try:
            content = file_path.read_bytes()
            return hashlib.sha256(content).hexdigest()
        except Exception:
            return ""

    def is_file_modified(self, file_path: Path, rel_key: str) -> bool:
        """Returns True if file has been modified or is new since last cache update."""
        current_hash = self.compute_hash(file_path)
        if not current_hash:
            return True

        previous_hash = self._cache.get(rel_key)
        if previous_hash != current_hash:
            self._cache[rel_key] = current_hash
            return True
        return False
