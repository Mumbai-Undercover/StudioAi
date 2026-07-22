"""
First-Class StudioAI Agent Framework.
"""

from abc import ABC, abstractmethod
from typing import Any

from loguru import logger

from packages.application.artifact_manager import ArtifactManager
from packages.application.model_router import ModelRouter
from packages.application.prompt_compiler import PromptCompiler
from packages.domain.models import AgentSpec, Artifact, Task


class BaseAgent(ABC):
    """Abstract Base Class for First-Class StudioAI Agents."""

    def __init__(
        self,
        spec: AgentSpec,
        model_router: ModelRouter,
        prompt_compiler: PromptCompiler | None = None,
        artifact_manager: ArtifactManager | None = None,
    ) -> None:
        self.spec = spec
        self.router = model_router
        self.compiler = prompt_compiler or PromptCompiler()
        self.artifact_manager = artifact_manager or ArtifactManager()

    @abstractmethod
    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        """Executes task using prompt compiler, model router, and artifact manager."""
        pass


class ArchitectAgent(BaseAgent):
    """Architect Agent designing system architecture and RFC specifications."""

    def __init__(self, model_router: ModelRouter, **kwargs: Any) -> None:
        spec = AgentSpec(
            name="ArchitectAgent",
            role="Architect",
            system_prompt="You are a Principal Software & Game Architect. Design robust, modular system architectures and write detailed technical RFCs.",
            capability_requirements=["architecture"],
        )
        super().__init__(spec, model_router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        logger.info(f"ArchitectAgent executing task '{task.title}'")
        compiled_prompt = self.compiler.compile(
            task=task,
            agent_spec=self.spec,
            feature=context.get("feature"),
            context_files=context.get("context_files"),
            memory_decisions=context.get("past_decisions"),
            knowledge_chunks=context.get("knowledge_chunks"),
            custom_instructions="Formulate architectural RFC specification.",
        )

        response = self.router.execute_routed("architecture", "generate", compiled_prompt)
        safe_title = task.title.replace(" ", "_")
        artifact = self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{safe_title}_RFC",
            artifact_type="RFC",
            content=response,
            extension=".md",
            summary=f"Architectural RFC for {task.title}",
        )
        return artifact


class ResearchAgent(BaseAgent):
    """Research Agent investigating technologies, patterns, and background documentation."""

    def __init__(self, model_router: ModelRouter, **kwargs: Any) -> None:
        spec = AgentSpec(
            name="ResearchAgent",
            role="Researcher",
            system_prompt="You are a Research Engineer. Investigate code libraries, APIs, patterns, and technical requirements.",
            capability_requirements=["research"],
        )
        super().__init__(spec, model_router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        logger.info(f"ResearchAgent executing task '{task.title}'")
        compiled_prompt = self.compiler.compile(
            task=task,
            agent_spec=self.spec,
            feature=context.get("feature"),
            knowledge_chunks=context.get("knowledge_chunks"),
            custom_instructions="Conduct research analysis.",
        )

        response = self.router.execute_routed("research", "generate", compiled_prompt)
        artifact = self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{task.title.replace(' ', '_')}_Research",
            artifact_type="Research",
            content=response,
            extension=".md",
            summary=f"Research documentation for {task.title}",
        )
        return artifact


class CodingAgent(BaseAgent):
    """Coding Agent generating production implementation code."""

    def __init__(self, model_router: ModelRouter, **kwargs: Any) -> None:
        spec = AgentSpec(
            name="CodingAgent",
            role="Coder",
            system_prompt="You are a Senior Software Engineer. Implement clean, efficient, production-ready code with complete error handling.",
            capability_requirements=["coding"],
        )
        super().__init__(spec, model_router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        logger.info(f"CodingAgent executing task '{task.title}'")
        compiled_prompt = self.compiler.compile(
            task=task,
            agent_spec=self.spec,
            feature=context.get("feature"),
            context_files=context.get("context_files"),
            custom_instructions="Write production C++/Python implementation code.",
        )

        response = self.router.execute_routed("coding", "generate", compiled_prompt)
        artifact = self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{task.title.replace(' ', '_')}_Code",
            artifact_type="Code",
            content=response,
            extension=".cpp",
            summary=f"Source implementation code for {task.title}",
        )
        return artifact


class ReviewAgent(BaseAgent):
    """Review Agent auditing code quality, security, and architecture alignment."""

    def __init__(self, model_router: ModelRouter, **kwargs: Any) -> None:
        spec = AgentSpec(
            name="ReviewAgent",
            role="Reviewer",
            system_prompt="You are a Code Quality & Security Auditor. Thoroughly review code diffs for bugs, anti-patterns, performance bottlenecks, and adherence to architecture.",
            capability_requirements=["review"],
        )
        super().__init__(spec, model_router, **kwargs)

    def execute(self, task: Task, context: dict[str, Any]) -> Artifact:
        logger.info(f"ReviewAgent executing task '{task.title}'")
        code_content = context.get("code_content", "")
        compiled_prompt = self.compiler.compile(
            task=task,
            agent_spec=self.spec,
            feature=context.get("feature"),
            custom_instructions=f"Review implementation:\n\n{code_content}",
        )

        response = self.router.execute_routed("writing", "review", compiled_prompt)
        artifact = self.artifact_manager.store_artifact(
            feature_id=task.feature_id,
            name=f"{task.title.replace(' ', '_')}_Review",
            artifact_type="Review",
            content=response,
            extension=".md",
            summary=f"Code review feedback for {task.title}",
        )
        return artifact
