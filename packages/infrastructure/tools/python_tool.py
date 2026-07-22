"""
Python Sandbox Tool Adapter for Script Execution and Verification.
"""

import sys
from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool
from packages.infrastructure.tools.shell_tool import ShellTool


class PythonTool(BaseTool):
    name = "PythonTool"
    description = "Executes Python scripts and unit tests within a sandbox environment."

    def __init__(self) -> None:
        self.shell = ShellTool()

    def run_script(self, script_path: str) -> dict[str, Any]:
        """Runs a Python script."""
        logger.info(f"PythonTool: Executing script '{script_path}'...")
        cmd = f'"{sys.executable}" "{script_path}"'
        return self.shell.run_command(cmd, timeout_seconds=60)

    def run_tests(self, test_path: str = "tests") -> dict[str, Any]:
        """Runs pytest suite."""
        logger.info(f"PythonTool: Running test suite at '{test_path}'...")
        cmd = f'"{sys.executable}" -m pytest "{test_path}"'
        return self.shell.run_command(cmd, timeout_seconds=180)

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "run_script":
            return self.run_script(kwargs.get("script_path", "main.py"))
        elif action == "run_tests":
            return self.run_tests(kwargs.get("test_path", "tests"))
        raise ValueError(f"PythonTool does not support action: {action}")
