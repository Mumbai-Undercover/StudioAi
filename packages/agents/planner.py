"""
Planner Agent for Roadmap & Task Decomposition.
"""

from typing import Any

from packages.application.agent_framework import BaseAgent
from packages.application.model_router import ModelRouter
from packages.domain.models import AgentSpec, Artifact, Task


class PlannerAgent(BaseAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        spec = AgentSpec(
            name="PlannerAgent",
            role="Planner",
            system_prompt="You are a Project Manager. Decompose feature goals into tasks.",
            capability_requirements=["planning"],
        )
        super().__init__(spec, router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        compiled_prompt = self.compiler.compile(
            task=task, agent_spec=self.spec, custom_instructions="Decompose feature tasks."
        )
        response = self.router.execute_routed("architecture", "generate", compiled_prompt)
        return self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{task.title.replace(' ', '_')}_Plan",
            artifact_type="Plan",
            content=response,
            extension=".md",
            summary=f"Task plan for {task.title}",
        )
