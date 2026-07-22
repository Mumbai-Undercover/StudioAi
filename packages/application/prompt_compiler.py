from pathlib import Path

import jinja2
from loguru import logger

from packages.domain.models import AgentSpec, Feature, Task


class PromptCompiler:
    """Compiles structured, reusable, and validated prompts for AI Agent execution using Jinja2 templates."""

    def __init__(
        self, templates_dir: Path | str = "templates/prompts", global_standards: str | None = None
    ) -> None:
        self.templates_dir = Path(templates_dir).resolve()
        self.global_standards = global_standards or (
            "Standard Clean Architecture, SOLID design principles, PEP 8 / UE C++ guidelines, "
            "complete error handling, zero silent failures."
        )
        self.jinja_env: jinja2.Environment | None = None
        if self.templates_dir.exists():
            self.jinja_env = jinja2.Environment(
                loader=jinja2.FileSystemLoader(str(self.templates_dir))
            )

    def compile(
        self,
        task: Task,
        agent_spec: AgentSpec,
        feature: Feature | None = None,
        context_files: dict[str, str] | None = None,
        memory_decisions: list[str] | None = None,
        knowledge_chunks: list[str] | None = None,
        custom_instructions: str | None = None,
    ) -> str:
        """Compiles a unified prompt string from domain objects, context, and persona specs."""
        logger.info(
            f"PromptCompiler compiling prompt for Task '{task.title}' & Agent '{agent_spec.name}'"
        )

        sections: list[str] = [
            f"# SYSTEM ROLE: {agent_spec.role}",
            agent_spec.system_prompt,
            "",
            "## WORKSPACE SCOPE",
            f"**Project Feature**: {feature.name if feature else 'Global'}",
            f"**Git Branch**: {feature.git_branch if feature else 'main'}",
            f"**Task Title**: {task.title}",
            f"**Task Description**: {task.description}",
            "",
            "## CODING & ARCHITECTURE STANDARDS",
            self.global_standards,
            "",
        ]

        if memory_decisions:
            sections.extend(
                ["## PROJECT MEMORY & DECISIONS", *[f"- {d}" for d in memory_decisions], ""]
            )

        if knowledge_chunks:
            sections.extend(
                [
                    "## RELEVANT REPOSITORY DOCUMENTATION",
                    *[f"```\n{chunk}\n```" for chunk in knowledge_chunks],
                    "",
                ]
            )

        if context_files:
            sections.append("## RELEVANT FILE CONTEXT")
            for rel_path, content in context_files.items():
                sections.extend([f"### File: {rel_path}", "```", content, "```", ""])

        sections.extend(
            [
                "## ACTION INSTRUCTION",
                custom_instructions or f"Perform the required engineering task: {task.title}",
            ]
        )

        compiled_prompt = "\n".join(sections)
        logger.debug(f"Compiled prompt length: {len(compiled_prompt)} characters.")
        return compiled_prompt
