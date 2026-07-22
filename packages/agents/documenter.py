"""
Documenter Agent for Technical Documentation.
"""

from typing import Any

from packages.application.agent_framework import BaseAgent
from packages.application.model_router import ModelRouter
from packages.domain.models import AgentSpec, Artifact, Task


class DocumenterAgent(BaseAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        spec = AgentSpec(
            name="DocumenterAgent",
            role="Documenter",
            system_prompt="You are a Technical Writer. Generate documentation and walkthroughs.",
            capability_requirements=["writing"],
        )
        super().__init__(spec, router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        compiled_prompt = self.compiler.compile(
            task=task, agent_spec=self.spec, custom_instructions="Generate documentation."
        )
        response = self.router.execute_routed("writing", "generate", compiled_prompt)
        return self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{task.title.replace(' ', '_')}_Docs",
            artifact_type="Documentation",
            content=response,
            extension=".md",
            summary=f"Documentation for {task.title}",
        )
