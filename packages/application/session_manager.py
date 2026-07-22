"""
StudioAI Session Manager for Pause, Persistence, and Resumption of Work.
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger


class SessionManager:
    """Manages development sessions enabling work pause, state saving, and resumption."""

    def __init__(self, sessions_dir: Path | str = ".studioai/sessions") -> None:
        self.sessions_dir = Path(sessions_dir).resolve()
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.current_session_id: str | None = None
        self.active_context: dict[str, Any] = {}

    def create_session(self, session_id: str, goal: str) -> dict[str, Any]:
        """Creates and initializes a new development session."""
        self.current_session_id = session_id
        session_data = {
            "session_id": session_id,
            "goal": goal,
            "created_at": datetime.now(UTC).isoformat(),
            "status": "ACTIVE",
            "executed_steps": [],
            "artifacts_managed": [],
        }
        self.save_session(session_data)
        return session_data

    def save_session(self, session_data: dict[str, Any]) -> None:
        """Persists session state to disk."""
        session_id = session_data.get("session_id", "default_session")
        file_path = self.sessions_dir / f"{session_id}.json"
        try:
            file_path.write_text(json.dumps(session_data, indent=2), encoding="utf-8")
            logger.debug(f"SessionManager saved session '{session_id}' to disk.")
        except Exception as e:
            logger.error(f"SessionManager failed saving session: {e}")

    def load_session(self, session_id: str) -> dict[str, Any] | None:
        """Loads and resumes a saved session by ID."""
        file_path = self.sessions_dir / f"{session_id}.json"
        if not file_path.exists():
            return None
        try:
            data = json.loads(file_path.read_text(encoding="utf-8"))
            self.current_session_id = session_id
            self.active_context = data
            logger.info(
                f"SessionManager resumed session '{session_id}' "
                f"({len(data.get('executed_steps', []))} steps completed)"
            )
            return data
        except Exception as e:
            logger.error(f"SessionManager failed loading session '{session_id}': {e}")
            return None
