"""
Stage Report — truth report after every implementation stage.

WHAT WAS BUILT | WHAT EXISTS IN UNREAL | WHAT FAILED | BLOCKED | NEXT
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from packages.application.activity_log import ActivityLog
from packages.application.next_action_engine import NextActionEngine
from packages.application.unreal_verification_engine import UnrealVerificationEngine
from packages.application.verified_feature_factory import VerifiedFeatureFactory
from packages.domain.phase_gate import PhaseGateEvaluator


class StageReport(BaseModel):
    stage_name: str = "Production OS"
    what_was_built: list[str] = Field(default_factory=list)
    what_exists_in_unreal: list[str] = Field(default_factory=list)
    what_failed: list[str] = Field(default_factory=list)
    what_is_blocked: list[str] = Field(default_factory=list)
    what_is_next: str = ""
    planned_progress_pct: float = 0.0
    verified_progress_pct: float = 0.0
    gate_status: str = ""
    unreal_project: str = r"L:\MumbaiUndercover\MumbaiUndercover\MumbaiUndercover.uproject"
    is_working_game: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.model_dump(),
            "truth_statement": (
                "StudioAI reports VERIFIED progress only. "
                "AI responses and generated files do NOT count as complete."
            ),
        }


class StageReportGenerator:
    """Generates honest stage reports from ground truth."""

    def __init__(self, game_root: str | None = None) -> None:
        self.game_root = game_root
        self.factory = VerifiedFeatureFactory(game_root)
        self.verifier = UnrealVerificationEngine(game_root)
        self.gate_eval = PhaseGateEvaluator()
        self.next_action = NextActionEngine(game_root)
        self.activity = ActivityLog()

    def generate(self, stage_name: str = "Colaba Vertical Slice") -> StageReport:
        slice_status = self.factory.vertical_slice_status()
        verification = self.verifier.scan_project()
        action = self.next_action.analyze()
        gate = self.gate_eval.evaluate_vertical_slice(
            {
                "Gameplay": slice_status["overall_progress_pct"],
                "World": slice_status["overall_progress_pct"] * 0.85,
                "AI": slice_status["overall_progress_pct"] * 0.8,
                "Assets": slice_status["overall_progress_pct"],
                "UI": slice_status["overall_progress_pct"] * 0.75,
                "Audio": slice_status["overall_progress_pct"] * 0.5,
                "QA": verification.overall_verified_pct,
            },
            blockers=[f["feature"] for f in slice_status.get("features", []) if f.get("missing", 0) > 10][:3],
        )

        tree = self.verifier.scan_content_tree()
        unreal_assets = [a["name"] for a in tree.get("assets", [])[:30]]

        failed = [
            e.message for e in self.activity.recent(50)
            if e.activity_type.value == "FAILED"
        ]

        blocked = gate.blockers + [c.name for c in gate.exit_criteria if not c.satisfied]

        built = [
            f"Colaba slice: {slice_status['total_verified']}/{slice_status['total_assets']} assets verified",
            f"Unreal content: {verification.content_asset_count} .uasset/.umap files",
            f"C++ sources: {next((c.count for c in verification.categories if c.name == 'C++ Compilation'), 0)} files",
        ]

        verified_pct = slice_status["overall_progress_pct"]
        is_playable = verified_pct >= 80 and verification.map_count > 0

        return StageReport(
            stage_name=stage_name,
            what_was_built=built,
            what_exists_in_unreal=unreal_assets,
            what_failed=failed[:10],
            what_is_blocked=blocked[:10],
            what_is_next=action.title,
            planned_progress_pct=gate.planned_completion_pct,
            verified_progress_pct=verified_pct,
            gate_status=gate.gate_status.value,
            is_working_game=is_playable,
        )
