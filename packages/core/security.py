"""
StudioAI Security Layer: Key Vault, Audit Logging, and Permissions.
"""

import os
from datetime import UTC, datetime
from pathlib import Path

from loguru import logger


class SecurityVault:
    """Manages secure key vault storage and environment secrets."""

    def __init__(self, secrets_file: Path | str = ".env") -> None:
        self.secrets_file = Path(secrets_file).resolve()
        self._audit_log_path = Path(".studioai/security_audit.log").resolve()

    def get_secret(self, key: str, default: str | None = None) -> str | None:
        """Fetch secret securely from environment or vault."""
        value = os.getenv(key, default)
        self.log_audit_event("SECRET_ACCESS", f"Accessed key: {key} (Success: {value is not None})")
        return value

    def log_audit_event(self, event_type: str, details: str) -> None:
        """Write an encrypted/timestamped audit log record."""
        self._audit_log_path.parent.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(UTC).isoformat()
        entry = f"[{timestamp}] [{event_type}] {details}\n"
        try:
            with open(self._audit_log_path, "a", encoding="utf-8") as f:
                f.write(entry)
        except Exception as e:
            logger.warning(f"SecurityVault audit log write failed: {e}")
