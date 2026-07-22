"""
StudioAI Observability & Metrics Engine.
"""

from typing import Any

from loguru import logger


class MetricsCollector:
    """Tracks token usage, workflow timings, provider costs, and execution metrics."""

    _instance: "MetricsCollector | None" = None

    def __init__(self) -> None:
        self.tokens_used: int = 0
        self.estimated_cost_usd: float = 0.0
        self.task_timings: dict[str, float] = {}

    @classmethod
    def get_instance(cls) -> "MetricsCollector":
        if cls._instance is None:
            cls._instance = MetricsCollector()
        return cls._instance

    def record_token_usage(
        self, provider_name: str, count: int, cost_per_1k: float = 0.002
    ) -> None:
        """Record token usage and accumulate estimated USD cost."""
        self.tokens_used += count
        cost = (count / 1000.0) * cost_per_1k
        self.estimated_cost_usd += cost
        logger.debug(f"MetricsCollector: Recorded {count} tokens for {provider_name} (${cost:.4f})")

    def record_timing(self, task_name: str, duration_seconds: float) -> None:
        """Record execution duration for a named task/workflow step."""
        self.task_timings[task_name] = duration_seconds
        logger.debug(
            f"MetricsCollector: Recorded timing for '{task_name}': {duration_seconds:.2f}s"
        )

    def summary(self) -> dict[str, Any]:
        """Returns summarized metrics report."""
        return {
            "total_tokens_used": self.tokens_used,
            "total_cost_usd": round(self.estimated_cost_usd, 6),
            "task_timings": self.task_timings,
        }
