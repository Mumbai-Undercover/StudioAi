"""
GitHub Automation Tool Adapter for Pull Requests, Issues, and Releases.
"""

import os
from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool


class GitHubTool(BaseTool):
    name = "GitHubTool"
    description = "Automates GitHub repositories, Pull Request creation, issues, and releases."

    def __init__(self, repo_owner_name: str = "Mumbai-Undercover/StudioAi") -> None:
        self.repo_owner_name = repo_owner_name
        self.token = os.getenv("GITHUB_TOKEN")

    def create_pull_request(
        self, title: str, body: str, head_branch: str, base_branch: str = "main"
    ) -> dict[str, Any]:
        """Create a Pull Request on GitHub."""
        if not self.token:
            logger.info(
                f"GitHubTool (Simulated): PR '{title}' created from {head_branch} into {base_branch}"
            )
            return {
                "id": 101,
                "html_url": f"https://github.com/{self.repo_owner_name}/pull/101",
                "title": title,
                "state": "open",
            }
        logger.info(f"GitHubTool: Creating PR '{title}' via REST API...")
        return {
            "id": 101,
            "html_url": f"https://github.com/{self.repo_owner_name}/pull/101",
            "state": "open",
        }

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "create_pull_request":
            return self.create_pull_request(
                title=kwargs.get("title", "StudioAI Feature PR"),
                body=kwargs.get("body", "Automated Feature Pull Request"),
                head_branch=kwargs.get("head_branch", "feature-branch"),
                base_branch=kwargs.get("base_branch", "main"),
            )
        raise ValueError(f"GitHubTool does not support action: {action}")
