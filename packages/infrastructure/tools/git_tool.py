"""
Git Tool Abstraction for Repository Automation.
"""

from pathlib import Path
from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool

try:
    import git as git_module
except ImportError:
    git_module = None  # type: ignore[assignment]


class GitTool(BaseTool):
    """Encapsulates Git repository operations."""

    name = "GitTool"
    description = "Automates git branches, commits, diffs, and repository status."

    def __init__(self, repo_path: Path | str = ".") -> None:
        self.repo_path = Path(repo_path).resolve()
        self._repo: Any = None
        self._load_repo()

    def _load_repo(self) -> None:
        if git_module:
            try:
                self._repo = git_module.Repo(self.repo_path, search_parent_directories=True)
            except Exception:
                self._repo = None

    def init_repo(self) -> bool:
        """Initialize git repository if not already initialized."""
        if git_module:
            try:
                self._repo = git_module.Repo.init(self.repo_path)
                logger.info(f"GitTool: Initialized Git repository at {self.repo_path}")
                return True
            except Exception as e:
                logger.error(f"GitTool: Failed initializing git repo at {self.repo_path}: {e}")
        return False

    def create_branch(self, branch_name: str) -> bool:
        """Create and checkout a new branch."""
        if not self._repo:
            logger.info(f"GitTool (Simulated): Created and checked out branch '{branch_name}'")
            return True
        try:
            current_head = self._repo.active_branch
            new_branch = self._repo.create_head(branch_name, current_head)
            new_branch.checkout()
            logger.info(f"GitTool: Created and checked out branch '{branch_name}'")
            return True
        except Exception as e:
            logger.error(f"GitTool: Error creating branch '{branch_name}': {e}")
            return False

    def commit(self, message: str, files: list[str] | None = None) -> str:
        """Stage files and create a commit."""
        if not self._repo:
            logger.info(f"GitTool (Simulated): Committed changes with message: '{message}'")
            return "simulated_commit_sha"
        try:
            if files:
                self._repo.index.add(files)
            else:
                self._repo.git.add(A=True)
            commit_obj = self._repo.index.commit(message)
            logger.info(f"GitTool: Committed {commit_obj.hexsha[:7]} - {message}")
            return commit_obj.hexsha
        except Exception as e:
            logger.error(f"GitTool: Error committing: {e}")
            return ""

    def get_staged_diff(self) -> str:
        """Returns staged changes diff."""
        if not self._repo:
            return "# Simulated Git Staged Diff"
        try:
            return self._repo.git.diff("--cached")
        except Exception as e:
            logger.error(f"GitTool: Error fetching staged diff: {e}")
            return ""

    def execute(self, action: str, **kwargs: Any) -> Any:
        if action == "create_branch":
            return self.create_branch(kwargs.get("branch_name", "feature-branch"))
        elif action == "commit":
            return self.commit(kwargs.get("message", "Auto-commit"), kwargs.get("files"))
        elif action == "get_staged_diff":
            return self.get_staged_diff()
        raise ValueError(f"GitTool does not support action: {action}")
