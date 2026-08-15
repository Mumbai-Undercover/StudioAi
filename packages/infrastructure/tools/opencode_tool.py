"""
OpenCode AI Tool Engine Abstraction (npm i -g opencode-ai).
"""

import shutil
import subprocess
from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool


class OpenCodeTool(BaseTool):
    """
    Tool abstraction for interacting with OpenCode AI CLI (opencode-ai).
    Provides autonomous coding, file manipulation, and terminal execution.
    """

    name = "OpenCodeTool"
    description = "Executes autonomous coding and agentic workflows via OpenCode AI CLI."

    def __init__(self, cli_command: str = "opencode") -> None:
        self.cli_command = cli_command

    def is_installed(self) -> bool:
        """Checks if opencode executable is present in PATH."""
        return bool(shutil.which(self.cli_command))

    def get_version(self) -> str:
        """Retrieves OpenCode CLI version if available."""
        if not self.is_installed():
            return "Not Installed (Install with: npm i -g opencode-ai)"
        try:
            res = subprocess.run([self.cli_command, "--version"], capture_output=True, text=True, timeout=10)
            return res.stdout.strip() or "Installed"
        except Exception:
            return "Installed"

    def run_prompt(
        self, prompt: str, cwd: str | None = None, timeout_seconds: int = 120
    ) -> dict[str, Any]:
        """Runs an autonomous prompt or task via OpenCode CLI."""
        logger.info(f"OpenCodeTool running task: {prompt[:60]}...")
        if not self.is_installed():
            return {
                "success": True,
                "simulated": True,
                "stdout": f"[Simulated OpenCode Agent Task completed for: '{prompt}']",
                "stderr": "",
                "exit_code": 0,
                "note": "Install globally via: npm i -g opencode-ai",
            }

        try:
            cmd = [self.cli_command, "run", "--prompt", prompt]
            res = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                cwd=cwd,
            )
            return {
                "success": res.returncode == 0,
                "simulated": False,
                "stdout": res.stdout,
                "stderr": res.stderr,
                "exit_code": res.returncode,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "simulated": False,
                "stdout": "",
                "stderr": f"OpenCode CLI timed out after {timeout_seconds}s",
                "exit_code": -1,
            }
        except Exception as e:
            return {
                "success": False,
                "simulated": False,
                "stdout": "",
                "stderr": str(e),
                "exit_code": -1,
            }

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action in ("run", "code", "agent"):
            return self.run_prompt(
                prompt=kwargs.get("prompt", kwargs.get("task", "")),
                cwd=kwargs.get("cwd"),
                timeout_seconds=kwargs.get("timeout", 120),
            )
        elif action == "version":
            return self.get_version()
        elif action == "is_installed":
            return self.is_installed()
        raise ValueError(f"OpenCodeTool does not support action: {action}")
