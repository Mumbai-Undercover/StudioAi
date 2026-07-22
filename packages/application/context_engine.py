"""
StudioAI Focused Context Engine.
"""

from pathlib import Path
from typing import Any

from loguru import logger

from packages.domain.models import Feature, Task


class ContextEngine:
    """Builds focused context packages for AI prompts by combining files, docs, and memory."""

    def __init__(self, workspace_root: Path | str = ".") -> None:
        self.workspace_root = Path(workspace_root).resolve()

    def build_context(
        self,
        task: Task,
        feature: Feature | None = None,
        relevant_files: list[Path | str] | None = None,
        architecture_docs: list[str] | None = None,
        past_decisions: list[str] | None = None,
        coding_standards: str | None = None,
    ) -> dict[str, Any]:
        """Assembles a structured context object for prompt assembly."""
        logger.info(f"ContextEngine building context for task: '{task.title}'")

        file_contents: dict[str, str] = {}
        if relevant_files:
            for file_ref in relevant_files:
                file_path = self.workspace_root / file_ref
                if file_path.exists() and file_path.is_file():
                    try:
                        file_contents[str(file_ref)] = file_path.read_text(
                            encoding="utf-8", errors="ignore"
                        )
                    except Exception as e:
                        logger.warning(f"Could not read context file {file_path}: {e}")

        context_package = {
            "task_title": task.title,
            "task_description": task.description,
            "feature_name": feature.name if feature else "General",
            "git_branch": feature.git_branch if feature else "main",
            "relevant_files": file_contents,
            "architecture_docs": architecture_docs or [],
            "past_decisions": past_decisions or [],
            "coding_standards": coding_standards
            or "Follow standard clean architecture and PEP 8 guidelines.",
        }

        return context_package

    def assemble_prompt(self, context: dict[str, Any], instruction: str) -> str:
        """Assembles context dictionary and instruction into a clean formatted prompt."""
        prompt_parts: list[str] = [
            f"# TASK: {context.get('task_title', 'Engine Task')}",
            f"**Feature**: {context.get('feature_name', 'General')}",
            f"**Description**: {context.get('task_description', '')}",
            "",
            "## Coding & Architecture Standards",
            context.get("coding_standards", ""),
            "",
        ]

        past_decisions = context.get("past_decisions", [])
        if past_decisions:
            prompt_parts.extend(
                ["## Prior Architecture Decisions", *[f"- {d}" for d in past_decisions], ""]
            )

        file_contents = context.get("relevant_files", {})
        if file_contents:
            prompt_parts.append("## Relevant Files")
            for filename, content in file_contents.items():
                prompt_parts.extend([f"### File: {filename}", "```", content, "```", ""])

        prompt_parts.extend(["## Instruction", instruction])

        return "\n".join(prompt_parts)
