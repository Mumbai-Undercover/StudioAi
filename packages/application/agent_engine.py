"""
StudioAI Agent Strategy Engine.
"""

from loguru import logger

from packages.application.model_router import ModelRouter
from packages.domain.models import AgentSpec, Task


class BaseAgent:
    """Base class for Agent Strategy Personas."""

    def __init__(self, spec: AgentSpec, model_router: ModelRouter) -> None:
        self.spec = spec
        self.router = model_router

    def execute_task(self, task: Task, context_prompt: str, capability: str) -> str:
        """Executes task prompt using the routed provider for the capability."""
        logger.info(
            f"Agent '{self.spec.name}' ({self.spec.role}) executing task '{task.title}' via capability '{capability}'"
        )
        full_prompt = f"SYSTEM: {self.spec.system_prompt}\n\n{context_prompt}"
        return self.router.execute_routed(capability, "generate", full_prompt)


class ArchitectAgent(BaseAgent):
    """Specialized Agent for System Design, RFCs, and Architectural Planning."""

    def __init__(self, model_router: ModelRouter) -> None:
        spec = AgentSpec(
            name="ArchitectAgent",
            role="Architect",
            system_prompt="You are a Principal Software & Game Architect. Design robust, modular system architectures and write detailed technical RFCs.",
            capability_requirements=["architecture"],
        )
        super().__init__(spec, model_router)


class CoderAgent(BaseAgent):
    """Specialized Agent for Source Code Generation and Refactoring."""

    def __init__(self, model_router: ModelRouter) -> None:
        spec = AgentSpec(
            name="CoderAgent",
            role="Coder",
            system_prompt="You are a Senior Software Engineer. Implement clean, efficient, production-ready code with complete error handling.",
            capability_requirements=["coding"],
        )
        super().__init__(spec, model_router)


class ReviewerAgent(BaseAgent):
    """Specialized Agent for Code Review, Security Audit, and Static Quality Analysis."""

    def __init__(self, model_router: ModelRouter) -> None:
        spec = AgentSpec(
            name="ReviewerAgent",
            role="Reviewer",
            system_prompt="You are a Code Quality & Security Auditor. Thoroughly review code diffs for bugs, anti-patterns, performance bottlenecks, and adherence to architecture.",
            capability_requirements=["review"],
        )
        super().__init__(spec, model_router)


class AgentEngine:
    """Manages and retrieves registered Agent strategies."""

    def __init__(self, model_router: ModelRouter) -> None:
        self.router = model_router
        self._agents: dict[str, BaseAgent] = {
            "architect": ArchitectAgent(model_router),
            "coder": CoderAgent(model_router),
            "reviewer": ReviewerAgent(model_router),
        }

    def get_agent(self, role: str) -> BaseAgent:
        agent = self._agents.get(role.lower())
        if not agent:
            # Fallback to CoderAgent
            return self._agents["coder"]
        return agent
