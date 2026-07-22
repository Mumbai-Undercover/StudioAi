"""
Tester Agent for Unit & Integration Test Automation.
"""

from typing import Any

from packages.application.agent_framework import BaseAgent
from packages.application.model_router import ModelRouter
from packages.domain.models import AgentSpec, Artifact, Task


class TesterAgent(BaseAgent):
    def __init__(self, model_router: ModelRouter | None = None, **kwargs: Any) -> None:
        router = model_router or ModelRouter()
        spec = AgentSpec(
            name="TesterAgent",
            role="Tester",
            system_prompt="You are a QA & Test Automation Engineer. Generate unit tests and test scaffolds.",
            capability_requirements=["coding"],
        )
        super().__init__(spec, router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        compiled_prompt = self.compiler.compile(
            task=task, agent_spec=self.spec, custom_instructions="Generate unit test suite."
        )
        response = self.router.execute_routed("coding", "generate", compiled_prompt)
        return self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{task.title.replace(' ', '_')}_Test",
            artifact_type="Test",
            content=response,
            extension=".py",
            summary=f"Automation tests for {task.title}",
        )
