"""
StudioAI Background Scheduler and Asynchronous Task Queue.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from loguru import logger


@dataclass
class JobTask:
    id: str
    name: str
    func: Callable[..., Any]
    kwargs: dict[str, Any] = field(default_factory=dict)
    status: str = "PENDING"  # PENDING, RUNNING, COMPLETED, FAILED
    result: Any = None
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


class BackgroundScheduler:
    """Asynchronous background scheduler managing task queues, execution, and retries."""

    _instance: "BackgroundScheduler | None" = None

    def __init__(self) -> None:
        self.queue: list[JobTask] = []
        self.completed: list[JobTask] = []

    @classmethod
    def get_instance(cls) -> "BackgroundScheduler":
        if cls._instance is None:
            cls._instance = BackgroundScheduler()
        return cls._instance

    def submit_job(
        self, job_id: str, name: str, func: Callable[..., Any], **kwargs: Any
    ) -> JobTask:
        """Enqueue a background job."""
        job = JobTask(id=job_id, name=name, func=func, kwargs=kwargs)
        self.queue.append(job)
        logger.info(f"BackgroundScheduler: Submitted job '{name}' [{job_id}]")
        return job

    def process_next_job(self) -> JobTask | None:
        """Processes the next job synchronously from the queue."""
        if not self.queue:
            return None

        job = self.queue.pop(0)
        job.status = "RUNNING"
        logger.info(f"BackgroundScheduler: Processing job '{job.name}'...")

        try:
            res = job.func(**job.kwargs)
            job.result = res
            job.status = "COMPLETED"
            logger.info(f"BackgroundScheduler: Completed job '{job.name}' successfully.")
        except Exception as e:
            job.status = "FAILED"
            job.result = str(e)
            logger.error(f"BackgroundScheduler: Job '{job.name}' failed: {e}")

        self.completed.append(job)
        return job
