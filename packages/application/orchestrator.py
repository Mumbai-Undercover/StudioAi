"""
StudioAI Autonomous Execution Engine and Orchestrator.
"""

from pathlib import Path

from loguru import logger

from packages.application.agent_framework import (
    ArchitectAgent,
    CodingAgent,
    ResearchAgent,
    ReviewAgent,
)
from packages.application.artifact_manager import ArtifactManager
from packages.application.event_bus import EventBus
from packages.application.model_router import ModelRouter
from packages.application.project_graph import ProjectKnowledgeGraph
from packages.application.prompt_compiler import PromptCompiler
from packages.domain.events import (
    FeatureCreatedEvent,
    TaskCompletedEvent,
    TaskStartedEvent,
)
from packages.domain.models import Feature, FeatureStatus, Task, TaskStatus
from packages.infrastructure.knowledge.indexer import KnowledgeIndexer
from packages.infrastructure.memory.store import ProjectMemoryStore
from packages.infrastructure.scanners.workspace_scanner import WorkspaceScanner
from packages.infrastructure.tools.fs_tool import FilesystemTool
from packages.infrastructure.tools.git_tool import GitTool
from packages.infrastructure.tools.registry import ToolRegistry
from packages.infrastructure.tools.shell_tool import ShellTool
from packages.infrastructure.tools.unreal_tool import UnrealTool


class AutonomousOrchestrator:
    """End-to-End Autonomous Orchestrator utilizing First-Class Agents, Prompt Compiler, Artifact Manager, and Knowledge Graph."""

    def __init__(
        self,
        event_bus: EventBus | None = None,
        model_router: ModelRouter | None = None,
        prompt_compiler: PromptCompiler | None = None,
        artifact_manager: ArtifactManager | None = None,
        memory_store: ProjectMemoryStore | None = None,
        knowledge_indexer: KnowledgeIndexer | None = None,
        project_graph: ProjectKnowledgeGraph | None = None,
        workspace_root: Path | str = ".",
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.bus = event_bus or EventBus.get_instance()

        if model_router:
            self.router = model_router
        else:
            self.router = ModelRouter()
            from packages.infrastructure.providers.claude_provider import ClaudeProvider
            from packages.infrastructure.providers.gemini_provider import GeminiProvider
            from packages.infrastructure.providers.groq_provider import GroqProvider
            from packages.infrastructure.providers.ollama_provider import OllamaProvider
            from packages.infrastructure.providers.openai_provider import OpenAIProvider

            self.router.register_provider("gemini", GeminiProvider())
            self.router.register_provider("chatgpt", OpenAIProvider())
            self.router.register_provider("groq", GroqProvider())
            self.router.register_provider("ollama", OllamaProvider())
            self.router.register_provider("claude", ClaudeProvider())

        self.compiler = prompt_compiler or PromptCompiler()
        self.artifact_mgr = artifact_manager or ArtifactManager(
            self.workspace_root / ".studioai" / "artifacts"
        )
        self.memory = memory_store or ProjectMemoryStore(
            self.workspace_root / ".studioai" / "memory.db"
        )
        self.indexer = knowledge_indexer or KnowledgeIndexer()
        self.graph = project_graph or ProjectKnowledgeGraph.get_instance()
        self.scanner = WorkspaceScanner(self.graph)

        # Tool Registry
        self.tool_registry = ToolRegistry.get_instance()
        self.tool_registry.register_tool(GitTool(self.workspace_root), ["git", "version_control"])
        self.tool_registry.register_tool(FilesystemTool(self.workspace_root), ["fs", "filesystem"])
        self.tool_registry.register_tool(ShellTool(), ["shell", "terminal"])
        self.tool_registry.register_tool(UnrealTool(), ["unreal", "build"])

        # First-Class Agents
        self.architect_agent = ArchitectAgent(
            self.router, prompt_compiler=self.compiler, artifact_manager=self.artifact_mgr
        )
        self.research_agent = ResearchAgent(
            self.router, prompt_compiler=self.compiler, artifact_manager=self.artifact_mgr
        )
        self.coding_agent = CodingAgent(
            self.router, prompt_compiler=self.compiler, artifact_manager=self.artifact_mgr
        )
        self.review_agent = ReviewAgent(
            self.router, prompt_compiler=self.compiler, artifact_manager=self.artifact_mgr
        )

    def _sanitize_name(self, goal: str) -> str:
        words = "".join(c if c.isalnum() or c.isspace() else "" for c in goal).split()
        return "".join(w.capitalize() for w in words[:4]) or "AutonomousFeature"

    def execute_goal(self, goal: str) -> Feature:
        """Executes full autonomous goal pipeline with first-class agents, prompt compiler, artifact manager, and graph indexing."""
        feature_name = self._sanitize_name(goal)
        branch_name = f"feature/{feature_name.lower()}"
        logger.info(f"AutonomousOrchestrator executing goal: '{goal}' (Feature: {feature_name})")

        # 1. Git Branch Creation via ToolRegistry
        self.tool_registry.execute_action("GitTool", "create_branch", branch_name=branch_name)

        # 2. Domain Feature & Knowledge Graph Node
        feature = Feature(name=feature_name, git_branch=branch_name, status=FeatureStatus.ACTIVE)
        self.graph.add_node(
            f"Feature:{feature_name}", "Feature", {"name": feature_name, "branch": branch_name}
        )
        self.bus.publish(FeatureCreatedEvent(feature_id=feature.id, feature_name=feature.name))

        # 3. Workspace Scanner & Knowledge Retrieval
        self.scanner.scan_project(self.workspace_root)
        self.indexer.index_directory(
            self.workspace_root, extensions=(".md", ".txt", ".py", ".yaml")
        )
        knowledge_chunks = [c.content for c in self.indexer.search_chunks_ranked(goal, top_k=3)]

        memory_records = self.memory.search_memory(feature_name)
        past_decisions = [f"{r['key']}: {r['value']}" for r in memory_records]

        # Step 1: Research Task
        res_task = Task(
            feature_id=feature.id,
            title=f"Research Goal: {goal}",
            workflow_name="Research",
            status=TaskStatus.IN_PROGRESS,
        )
        feature.tasks.append(res_task)
        self.bus.publish(TaskStartedEvent(task_id=res_task.id, task_title=res_task.title))

        res_context = {
            "feature": feature,
            "knowledge_chunks": knowledge_chunks,
            "past_decisions": past_decisions,
        }
        res_artifact = self.research_agent.execute(res_task, res_context)
        feature.artifacts.append(res_artifact)
        res_task.artifacts.append(res_artifact)
        res_task.status = TaskStatus.COMPLETED
        self.bus.publish(TaskCompletedEvent(task_id=res_task.id, artifacts_count=1))

        res_content = (
            res_artifact.filepath.read_text(encoding="utf-8")
            if res_artifact.filepath.exists()
            else "# Research RFC"
        )
        self.tool_registry.execute_action(
            "FilesystemTool",
            "write",
            path=f".studioai/features/{feature_name}/Research.md",
            content=res_content,
        )

        # Step 2: Code Generation Task
        code_task = Task(
            feature_id=feature.id,
            title=f"Generate Code for: {goal}",
            workflow_name="CodeGeneration",
            status=TaskStatus.IN_PROGRESS,
        )
        feature.tasks.append(code_task)
        self.bus.publish(TaskStartedEvent(task_id=code_task.id, task_title=code_task.title))

        code_context = {"feature": feature}
        code_artifact = self.coding_agent.execute(code_task, code_context)
        code_task.artifacts.append(code_artifact)
        feature.artifacts.append(code_artifact)
        code_task.status = TaskStatus.COMPLETED
        self.bus.publish(TaskCompletedEvent(task_id=code_task.id, artifacts_count=1))

        # Write generated code file to workspace feature directory
        code_filepath = f".studioai/features/{feature_name}/{feature_name}Controller.cpp"
        code_content = (
            code_artifact.filepath.read_text(encoding="utf-8")
            if code_artifact.filepath.exists()
            else "// Generated Implementation Code"
        )
        self.tool_registry.execute_action(
            "FilesystemTool", "write", path=code_filepath, content=code_content
        )

        # Step 3: Code Review Task
        rev_task = Task(
            feature_id=feature.id,
            title="AI Code Review",
            workflow_name="CodeReview",
            status=TaskStatus.IN_PROGRESS,
        )
        feature.tasks.append(rev_task)
        self.bus.publish(TaskStartedEvent(task_id=rev_task.id, task_title=rev_task.title))

        rev_context = {"feature": feature, "code_content": code_content}
        rev_artifact = self.review_agent.execute(rev_task, rev_context)
        rev_task.artifacts.append(rev_artifact)
        feature.artifacts.append(rev_artifact)
        rev_task.status = TaskStatus.COMPLETED
        self.bus.publish(TaskCompletedEvent(task_id=rev_task.id, artifacts_count=1))

        rev_content = (
            rev_artifact.filepath.read_text(encoding="utf-8")
            if rev_artifact.filepath.exists()
            else "# Code Review"
        )
        self.tool_registry.execute_action(
            "FilesystemTool",
            "write",
            path=f".studioai/features/{feature_name}/Review.md",
            content=rev_content,
        )

        # 4. Record to SQLite Memory Store & Graph
        self.memory.record_decision(
            feature_name=feature_name,
            key="AutonomousExecution",
            value=f"Completed research, coding, and code review for '{goal}'",
            category="Decision",
        )
        self.graph.add_node(f"Decision:{feature_name}_Execution", "Decision", {"goal": goal})
        self.graph.add_edge(
            f"Feature:{feature_name}", f"Decision:{feature_name}_Execution", "LOGGED"
        )

        # 5. Git Commit via ToolRegistry
        self.tool_registry.execute_action(
            "GitTool", "commit", message=f"StudioAI Autonomous: Completed feature {feature_name}"
        )

        feature.status = FeatureStatus.REVIEW
        logger.info(
            f"AutonomousOrchestrator finished goal execution: '{goal}' ({len(feature.artifacts)} artifacts managed)"
        )
        return feature
