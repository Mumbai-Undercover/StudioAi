"""
Granular Agent Execution Sandbox and Permission Validator.
"""

from loguru import logger


class PermissionDeniedException(Exception):
    """Raised when an agent role attempts an unauthorized tool action."""

    pass


class AgentPermissionSandbox:
    """Validates tool execution permissions based on agent roles."""

    ROLE_PERMISSIONS: dict[str, set[str]] = {
        "Architect": {"fs.read", "git.status", "graph.query", "search"},
        "Researcher": {"fs.read", "search", "web.read"},
        "Coder": {"fs.read", "fs.write", "git.branch", "git.commit", "shell.exec"},
        "Reviewer": {"fs.read", "git.diff"},
        "Admin": {"*"},
    }

    @classmethod
    def validate_permission(cls, role: str, action: str) -> bool:
        """Validates if role is granted permission for action."""
        allowed = cls.ROLE_PERMISSIONS.get(role, set())
        if "*" in allowed or action in allowed:
            return True

        logger.warning(f"PermissionSandbox DENIED action '{action}' for role '{role}'")
        return False

    @classmethod
    def enforce_permission(cls, role: str, action: str) -> None:
        if not cls.validate_permission(role, action):
            raise PermissionDeniedException(
                f"Role '{role}' is not granted permission for action '{action}'"
            )
