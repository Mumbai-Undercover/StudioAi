"""
Docker Engine Tool Adapter for Containerized Builds and Testing.
"""

from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool
from packages.infrastructure.tools.shell_tool import ShellTool


class DockerTool(BaseTool):
    name = "DockerTool"
    description = (
        "Automates Docker image builds, container execution, and test sandbox environments."
    )

    def __init__(self) -> None:
        self.shell = ShellTool()

    def build_image(self, tag: str, dockerfile_path: str = "Dockerfile") -> dict[str, Any]:
        """Builds a Docker image."""
        logger.info(f"DockerTool: Building container image '{tag}'...")
        cmd = f"docker build -t {tag} -f {dockerfile_path} ."
        return self.shell.run_command(cmd, timeout_seconds=300)

    def run_container(self, tag: str, command: str = "") -> dict[str, Any]:
        """Runs a Docker container."""
        logger.info(f"DockerTool: Running container '{tag}' with command '{command}'...")
        cmd = f"docker run --rm {tag} {command}"
        return self.shell.run_command(cmd, timeout_seconds=120)

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "build":
            return self.build_image(
                kwargs.get("tag", "studioai-app"), kwargs.get("dockerfile_path", "Dockerfile")
            )
        elif action == "run":
            return self.run_container(kwargs.get("tag", "studioai-app"), kwargs.get("command", ""))
        raise ValueError(f"DockerTool does not support action: {action}")
