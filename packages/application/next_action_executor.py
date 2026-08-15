"""
Next Action Executor — runs the Producer Agent's recommended action.

Maps action IDs to real operations (dedupe, generate missing, open Unreal, etc.).
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from packages.application.activity_log import ActivityLog, ActivityType
from packages.application.next_action_engine import NextActionEngine, RecommendedAction
from packages.application.verified_feature_factory import VerifiedFeatureFactory


def _summarize_blocked_errors(errors: list[str]) -> str:
    """Turn raw asset errors into a short human-readable summary."""
    counts = {
        "pipeline": 0,
        "invalid_key": 0,
        "no_credits": 0,
        "missing_key": 0,
        "dependency": 0,
        "other": 0,
    }
    for err in errors:
        lower = err.lower()
        if "pipeline not yet wired" in lower or "automation script pending" in lower:
            counts["pipeline"] += 1
        elif "invalid api key" in lower or "http 401" in lower:
            counts["invalid_key"] += 1
        elif "http 402" in lower or "top up" in lower or "balance" in lower:
            counts["no_credits"] += 1
        elif "api unavailable" in lower or "not configured" in lower:
            counts["missing_key"] += 1
        elif "input mesh not found" in lower or "not found:" in lower:
            counts["dependency"] += 1
        else:
            counts["other"] += 1

    notes: list[str] = []
    if counts["invalid_key"]:
        notes.append(f"{counts['invalid_key']} invalid API key (check Alpha3D in .env)")
    if counts["no_credits"]:
        notes.append(f"{counts['no_credits']} need API credits top-up (Alpha3D)")
    if counts["missing_key"]:
        notes.append(f"{counts['missing_key']} missing API keys in .env")
    if counts["dependency"]:
        notes.append(f"{counts['dependency']} waiting on upstream mesh/asset")
    if counts["pipeline"]:
        notes.append(f"{counts['pipeline']} need DCC automation (Cascadeur/Blender)")
    if counts["other"]:
        notes.append(f"{counts['other']} other errors")
    return "; ".join(notes)


class ExecutionResult(BaseModel):
    success: bool
    action: dict[str, Any]
    message: str
    detail: str = ""
    navigate: str = ""  # dashboard view id
    data: dict[str, Any] = Field(default_factory=dict)


class NextActionExecutor:
    """Execute the current recommended next action."""

    def __init__(self, game_root: str | None = None) -> None:
        self.game_root = game_root
        self.engine = NextActionEngine(game_root)
        self.factory = VerifiedFeatureFactory(game_root)
        self.activity = ActivityLog()

    def execute(self) -> ExecutionResult:
        action = self.engine.analyze()

        # ── Auto-launch Unreal Editor if needed ──────────────────────────────
        try:
            from packages.integrations.unreal.launcher import ensure_running
            _ue_launch = ensure_running()
        except Exception:
            _ue_launch = {"launched": False, "already_running": False, "error": None}

        handler = {
            "act_dedupe_unreal_queue": self._dedupe_queue,
            "act_process_unreal_commands": self._process_unreal_commands,
            "act_review_phase_gate": self._review_phase_gate,
        }.get(action.id)

        if handler:
            result = handler(action)
            # Annotate with UE launch status
            result.data["ue_launch"] = _ue_launch
            return result

        if action.id.startswith("act_build_") or action.id.startswith("act_complete_"):
            result = self._generate_missing(action)
            result.data["ue_launch"] = _ue_launch
            return result

        return ExecutionResult(
            success=False,
            action=action.model_dump(),
            message=f"No executor for action: {action.id}",
            detail=action.reason,
        )

    def _dedupe_queue(self, action: RecommendedAction) -> ExecutionResult:
        from packages.integrations.unreal.bridge import UnrealAutomationBridge

        stats = UnrealAutomationBridge(self.game_root).dedupe_queue(archive=True)
        msg = f"Removed {stats.get('removed_duplicates', 0)} duplicates. {stats.get('unique_pending', 0)} unique commands remain."
        self.activity.log(msg, ActivityType.INFO, feature_name="Unreal Bridge")
        return ExecutionResult(
            success=True,
            action=action.model_dump(),
            message="Unreal queue deduped",
            detail=msg,
            navigate="unreal",
            data=stats,
        )

    def _process_unreal_commands(self, action: RecommendedAction) -> ExecutionResult:
        from packages.integrations.unreal.bridge import UnrealAutomationBridge
        from packages.integrations.unreal.launcher import is_editor_running, launch_editor

        stats = UnrealAutomationBridge(self.game_root).queue_stats()

        # Auto-launch if not already running
        launch_result: dict = {"launched": False, "already_running": is_editor_running()}
        if not launch_result["already_running"]:
            launch_result = launch_editor(wait_for_ready=False)

        if launch_result.get("launched"):
            launch_msg = "Unreal Editor is launching with Mumbai Undercover project…"
        elif launch_result.get("already_running"):
            launch_msg = "Unreal Editor already running"
        else:
            launch_msg = launch_result.get("error") or "Could not launch Unreal Editor"

        self.activity.log(
            f"Unreal: {stats['unique_pending']} commands queued. {launch_msg}",
            ActivityType.INFO,
            feature_name="Unreal Bridge",
        )
        return ExecutionResult(
            success=True,
            action=action.model_dump(),
            message="Unreal Editor launched" if launch_result.get("launched") else "Unreal Editor required",
            detail=(
                f"{stats['unique_pending']} unique commands queued. "
                f"{launch_msg} — StudioAI plugin will auto-process commands."
            ),
            navigate="unreal",
            data={**stats, "open_project_hint": True, "ue_launch": launch_result},
        )

    def _review_phase_gate(self, action: RecommendedAction) -> ExecutionResult:
        from packages.domain.phase_gate import PhaseGateEvaluator

        slice_status = self.factory.vertical_slice_status()
        gate = PhaseGateEvaluator().evaluate_vertical_slice(
            {"Gameplay": slice_status.get("overall_progress_pct", 0)},
        )
        return ExecutionResult(
            success=True,
            action=action.model_dump(),
            message="Phase gate review",
            detail=gate.summary().get("gate_status", gate.gate_status.value),
            navigate="qa",
            data=gate.summary(),
        )

    def _generate_missing(self, action: RecommendedAction) -> ExecutionResult:
        feature = self._resolve_feature(action)
        self.activity.log(
            f"Executing next action: generate missing for {feature}",
            ActivityType.PROCESSING,
            feature_name=feature,
        )
        try:
            result = self.factory.generate_missing(feature)
            status = result.status
            queued = sum(
                1 for q in result.queue
                if q.unreal_status in ("QUEUED", "IN_PRODUCTION") and not q.error
            )
            blocked = sum(1 for q in result.queue if q.unreal_status == "BLOCKED")
            success = status in ("IN_PROGRESS", "ALREADY_COMPLETE", "NO_MISSING", "BLOCKED") or queued > 0
            msg = f"Generate missing assets for {feature}: {status}"
            if queued:
                msg = f"Queued {queued} Unreal command(s) for {feature}"
            detail = ""
            if result.errors:
                detail = "; ".join(result.errors[:3])
                if blocked:
                    notes = _summarize_blocked_errors(result.errors)
                    if notes and queued:
                        detail += f" ({notes})"
            elif result.manifest_summary:
                detail = (
                    f"{result.manifest_summary.get('verified_count', 0)}/"
                    f"{result.manifest_summary.get('total_count', 0)} verified"
                )
            if queued:
                detail = (
                    f"{queued} command(s) queued for Unreal Editor. "
                    "Keep UE open with StudioAI plugin to create .uasset files."
                    + (f" {detail}" if detail else "")
                )
            self.activity.log(
                msg if success else f"Failed: {feature}",
                ActivityType.SUCCESS if success else ActivityType.FAILED,
                feature_name=feature,
            )
            return ExecutionResult(
                success=success,
                action=action.model_dump(),
                message=msg,
                detail=detail or action.reason,
                navigate="unreal" if queued else "assets",
                data={
                    "feature": feature,
                    "status": status,
                    "queued": queued,
                    "blocked": blocked,
                    "errors": result.errors,
                    "manifest_summary": result.manifest_summary,
                },
            )
        except Exception as exc:
            self.activity.log_failure(feature, str(exc), "Retry from Asset Studio")
            return ExecutionResult(
                success=False,
                action=action.model_dump(),
                message=f"Failed to generate missing assets for {feature}",
                detail=str(exc),
                navigate="assets",
            )

    @staticmethod
    def _resolve_feature(action: RecommendedAction) -> str:
        """Pick the feature to work on — prefer first blocked dependency."""
        if action.blocked_by:
            return action.blocked_by[0]
        if action.id.startswith("act_build_"):
            return action.id.replace("act_build_", "").replace("_", " ").title()
        if action.id.startswith("act_complete_"):
            return action.id.replace("act_complete_", "").replace("_", " ").title()
        return "Police Pursuit"
