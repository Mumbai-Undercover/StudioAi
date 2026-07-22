"""
StudioAI Feature-Oriented Engineering Orchestrator.
Elevates StudioAI to operate on Features end-to-end.
"""

from pathlib import Path

from loguru import logger

from packages.application.orchestrator import AutonomousOrchestrator
from packages.domain.models import Feature, FeatureStatus
from packages.infrastructure.tools.github_tool import GitHubTool


class FeatureOrchestrator:
    """Feature-Oriented Engineering Orchestrator translating high-level features into full software pipelines."""

    def __init__(self, workspace_root: Path | str = ".") -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.autonomous_engine = AutonomousOrchestrator(workspace_root=self.workspace_root)
        self.github_tool = GitHubTool()

    def build_feature(self, feature_goal: str, create_pull_request: bool = True) -> Feature:
        """Executes full end-to-end feature pipeline."""
        logger.info(f"FeatureOrchestrator starting Feature Pipeline for goal: '{feature_goal}'")

        # 1. Execute full autonomous research, coding, review, and git commit pipeline
        feature = self.autonomous_engine.execute_goal(feature_goal)

        # 2. Create GitHub Pull Request if enabled
        if create_pull_request:
            pr_res = self.github_tool.create_pull_request(
                title=f"StudioAI Feature: {feature.name}",
                body=f"Automated engineering orchestration for goal: '{feature_goal}'. Artifacts managed: {len(feature.artifacts)}.",
                head_branch=feature.git_branch,
                base_branch="main",
            )
            logger.info(f"FeatureOrchestrator created Pull Request: {pr_res.get('html_url')}")

        feature.status = FeatureStatus.REVIEW
        return feature
