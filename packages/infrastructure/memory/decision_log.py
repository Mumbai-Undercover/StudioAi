"""
Decision Log Service for Architectural & Code Decisions.
"""

from typing import Any

from packages.infrastructure.memory.store import ProjectMemoryStore


class DecisionLogService:
    """Specialized Memory Service for tracking architecture decisions, bug fixes, and reviews."""

    def __init__(self, memory_store: ProjectMemoryStore | None = None) -> None:
        self.store = memory_store or ProjectMemoryStore()

    def log_architecture_decision(self, feature_name: str, key: str, decision: str) -> None:
        self.store.record_decision(feature_name, key, decision, category="Architecture")

    def log_bug_fix(self, feature_name: str, bug_id: str, resolution: str) -> None:
        self.store.record_decision(feature_name, bug_id, resolution, category="BugFix")

    def get_feature_history(self, feature_name: str) -> list[dict[str, Any]]:
        return self.store.search_memory(feature_name)
