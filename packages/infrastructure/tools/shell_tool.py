"""
Shell Execution Tool Abstraction.
"""

import subprocess
from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool


class ShellTool(BaseTool):
    """Executes safe external system/shell commands with stdout/stderr capture and timeout controls."""

    name = "ShellTool"
    description = "Runs shell commands with timeout and output capture."

    def run_command(
        self, command: str, timeout_seconds: int = 60, cwd: str | None = None
    ) -> dict[str, Any]:
        """Executes a command and returns exit_code, stdout, and stderr."""
        logger.info(f"ShellTool executing: {command}")
        try:
            res = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                cwd=cwd,
            )
            return {
                "exit_code": res.returncode,
                "stdout": res.stdout,
                "stderr": res.stderr,
                "success": res.returncode == 0,
            }
        except subprocess.TimeoutExpired:
            logger.error(f"ShellTool command timed out after {timeout_seconds}s: {command}")
            return {
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Command timed out after {timeout_seconds} seconds",
                "success": False,
            }
        except Exception as e:
            logger.error(f"ShellTool error executing {command}: {e}")
            return {"exit_code": -1, "stdout": "", "stderr": str(e), "success": False}

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "run":
            return self.run_command(
                kwargs["command"],
                kwargs.get("timeout", 60),
                kwargs.get("cwd"),
            )
        raise ValueError(f"ShellTool does not support action: {action}")
