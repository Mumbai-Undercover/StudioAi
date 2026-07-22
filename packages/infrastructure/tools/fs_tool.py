"""
Filesystem Tool Abstraction.
"""

import shutil
from pathlib import Path
from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool


class FilesystemTool(BaseTool):
    """Encapsulates safe filesystem read, write, copy, move, and directory tree operations."""

    name = "FilesystemTool"
    description = "Provides read, write, copy, move, and tree search capabilities."

    def __init__(self, root_path: Path | str = ".") -> None:
        self.root_path = Path(root_path).resolve()

    def read_file(self, relative_path: str) -> str:
        target = self.root_path / relative_path
        if not target.exists():
            raise FileNotFoundError(f"File not found: {target}")
        return target.read_text(encoding="utf-8", errors="ignore")

    def write_file(self, relative_path: str, content: str) -> Path:
        target = self.root_path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        logger.info(f"FilesystemTool: Written {len(content)} bytes to {relative_path}")
        return target

    def copy_file(self, src_rel: str, dst_rel: str) -> Path:
        src = self.root_path / src_rel
        dst = self.root_path / dst_rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        logger.info(f"FilesystemTool: Copied {src_rel} -> {dst_rel}")
        return dst

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "read":
            return self.read_file(kwargs["path"])
        elif action == "write":
            return self.write_file(kwargs["path"], kwargs["content"])
        elif action == "copy":
            return self.copy_file(kwargs["src"], kwargs["dst"])
        raise ValueError(f"FilesystemTool does not support action: {action}")
