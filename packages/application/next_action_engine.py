"""
Next Action Engine — AI Producer that recommends exactly ONE primary next action.

Analyzes phase, milestone, dependencies, assets, Unreal status, blockers.
Does not recommend unrelated work when a dependency blocks the milestone.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from packages.application.verified_feature_factory import VerifiedFeatureFactory
from packages.domain.production_roadmap import ProductionRoadmap
from packages.domain.vertical_slice import VerticalSlicePlan


class RecommendedAction(BaseModel):
    id: str
    title: str
    reason: str
    category: str = "PRODUCTION"
    estimated_minutes: int = 30
    blocked_by: list[str] = Field(default_factory=list)
    dependencies_ready: dict[str, str] = Field(default_factory=dict)


class NextActionEngine:
    """Analyzes production state and returns one prioritized next action."""

    def __init__(self, game_root: str | None = None) -> None:
        self.game_root = game_root
        self.roadmap = ProductionRoadmap()
        self.factory = VerifiedFeatureFactory(game_root)
        self.slice = VerticalSlicePlan()

    def analyze(self) -> RecommendedAction:
        active = self.roadmap.get_active_phase()
        slice_status = self.factory.vertical_slice_status()

        # Find the most blocked Colaba feature with incomplete dependencies
        blocking_feature = self._find_blocking_feature(slice_status)

        if blocking_feature:
            return RecommendedAction(
                id=f"act_complete_{blocking_feature['feature'].lower().replace(' ', '_')}",
                title=f"Complete {blocking_feature['feature']}",
                reason=self._build_reason(blocking_feature),
                category="FEATURE_COMPLETION",
                estimated_minutes=45,
                blocked_by=blocking_feature.get("blocked_by", []),
                dependencies_ready=blocking_feature.get("deps_status", {}),
            )

        # Check for pending Unreal commands
        from packages.integrations.unreal.bridge import UnrealAutomationBridge
        stats = UnrealAutomationBridge(self.game_root).queue_stats()
        if stats["total_pending"] > 0:
            if stats["duplicate_count"] > 10:
                return RecommendedAction(
                    id="act_dedupe_unreal_queue",
                    title="Dedupe Unreal Command Queue",
                    reason=(
                        f"{stats['total_pending']} commands queued but only {stats['unique_pending']} unique. "
                        "Dedupe the queue, then open Unreal Editor with StudioAI plugin to process."
                    ),
                    category="UNREAL_INTEGRATION",
                    estimated_minutes=5,
                )
            return RecommendedAction(
                id="act_process_unreal_commands",
                title="Process Pending Unreal Editor Commands",
                reason=(
                    f"{stats['unique_pending']} unique asset commands queued. "
                    "Open Unreal Editor with StudioAI plugin to create real .uasset files."
                ),
                category="UNREAL_INTEGRATION",
                estimated_minutes=15,
            )

        # Default: advance lowest-progress Colaba feature
        features = slice_status.get("features", [])
        incomplete = sorted(
            [f for f in features if not f.get("production_ready")],
            key=lambda x: x.get("progress_pct", 0),
        )
        if incomplete:
            target = incomplete[0]
            return RecommendedAction(
                id=f"act_build_{target['feature'].lower().replace(' ', '_')}",
                title=f"Build & Verify {target['feature']}",
                reason=f"Lowest verified progress ({target['progress_pct']}%) in Colaba Vertical Slice. {target['missing']} assets missing in Unreal.",
                category="ASSET_PRODUCTION",
                estimated_minutes=60,
            )

        return RecommendedAction(
            id="act_review_phase_gate",
            title=f"Review Phase {active.phase_id} Exit Criteria",
            reason=f"Colaba features appear complete. Verify phase gate for '{active.name}' before advancing.",
            category="PHASE_GATE",
            estimated_minutes=20,
        )

    def _find_blocking_feature(self, slice_status: dict) -> dict[str, Any] | None:
        """Find a milestone feature blocked by incomplete dependencies."""
        dep_tree = self.slice.dependency_tree()
        features = {f["feature"]: f for f in slice_status.get("features", [])}

        # Police Pursuit is the key milestone — check its dependencies
        milestone_deps = {
            "Police Pursuit": ["Police AI", "Police Vehicle", "Traffic System"],
        }

        for milestone, deps in milestone_deps.items():
            feat = features.get(milestone, {})
            if feat.get("production_ready"):
                continue
            deps_status: dict[str, str] = {}
            blocked_by: list[str] = []
            for dep in deps:
                dep_feat = features.get(dep, {})
                if dep_feat.get("production_ready") or dep_feat.get("verified", 0) > 0:
                    deps_status[dep] = "ready"
                else:
                    deps_status[dep] = "incomplete"
                    blocked_by.append(dep)

            if blocked_by:
                return {
                    "feature": milestone,
                    "blocked_by": blocked_by,
                    "deps_status": deps_status,
                }
        return None

    @staticmethod
    def _build_reason(info: dict[str, Any]) -> str:
        lines = []
        for dep, status in info.get("deps_status", {}).items():
            icon = "✓" if status == "ready" else "✗"
            lines.append(f"{dep} = {status} {icon}")
        blocked = ", ".join(info.get("blocked_by", []))
        return f"Blocked by: {blocked}.\n" + "\n".join(lines)
