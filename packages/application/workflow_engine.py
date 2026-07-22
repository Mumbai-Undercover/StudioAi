"""
StudioAI Executable Workflow Engine.
"""

from collections.abc import Callable

from loguru import logger

from packages.application.event_bus import EventBus
from packages.domain.events import (
    ArtifactGeneratedEvent,
    TaskCompletedEvent,
    TaskStartedEvent,
)
from packages.domain.models import Artifact, Feature, Task, TaskStatus

StepHandler = Callable[[Feature, Task], Artifact | None]


class WorkflowEngine:
    """Orchestrates multi-step workflow pipelines, managing task state and event emissions."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.bus = event_bus or EventBus.get_instance()
        self._step_handlers: dict[str, StepHandler] = {}

    def register_step(self, step_name: str, handler: StepHandler) -> None:
        """Register a handler function for a workflow step."""
        self._step_handlers[step_name] = handler
        logger.info(f"Registered workflow step handler: {step_name}")

    def execute_feature_workflow(self, feature: Feature, workflow_steps: list[str]) -> Feature:
        """Executes a workflow pipeline for a feature."""
        logger.info(
            f"Executing workflow with {len(workflow_steps)} steps for Feature '{feature.name}'"
        )

        for step_name in workflow_steps:
            task = Task(
                feature_id=feature.id,
                title=f"Execute Step: {step_name}",
                workflow_name=step_name,
                status=TaskStatus.IN_PROGRESS,
            )
            feature.tasks.append(task)

            # Publish TaskStarted event
            self.bus.publish(TaskStartedEvent(task_id=task.id, task_title=task.title))

            handler = self._step_handlers.get(step_name)
            if handler:
                try:
                    artifact = handler(feature, task)
                    if artifact:
                        task.artifacts.append(artifact)
                        feature.artifacts.append(artifact)
                        self.bus.publish(
                            ArtifactGeneratedEvent(
                                artifact_id=artifact.id,
                                artifact_type=artifact.artifact_type,
                                filepath=str(artifact.filepath),
                            )
                        )

                    task.status = TaskStatus.COMPLETED
                    task.logs.append(f"Successfully completed step {step_name}")
                except Exception as e:
                    task.status = TaskStatus.FAILED
                    task.logs.append(f"Step {step_name} failed: {e}")
                    logger.error(f"Workflow step {step_name} failed: {e}")
            else:
                task.status = TaskStatus.COMPLETED
                task.logs.append(f"Step {step_name} executed (no custom step handler registered)")

            # Publish TaskCompleted event
            self.bus.publish(
                TaskCompletedEvent(task_id=task.id, artifacts_count=len(task.artifacts))
            )

        return feature
