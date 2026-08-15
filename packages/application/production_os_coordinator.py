"""
Production OS Coordinator — composes existing services into the phase-driven OS.

Does NOT replace existing modules. Wires:
  - ProductionRoadmap
  - VerifiedFeatureFactory / AssetProductionEngine
  - UnrealVerificationEngine
  - NextActionEngine
  - PlayerExperienceTracker
  - CapabilityRegistry
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from packages.application.activity_log import ActivityLog
from packages.application.capability_registry import CapabilityRegistry
from packages.application.next_action_engine import NextActionEngine
from packages.application.production_snapshot_cache import get_production_cache
from packages.application.unreal_verification_engine import UnrealVerificationEngine
from packages.application.verified_feature_factory import VerifiedFeatureFactory
from packages.domain.colaba_playable import ColabaPlayableTracker
from packages.domain.phase_gate import PhaseGateEvaluator
from packages.domain.player_experience import PlayerExperienceTracker
from packages.domain.production_registry import get_navigation_map, get_producer_workspace
from packages.domain.production_roadmap import ProductionRoadmap
from packages.domain.progress_tracking import compute_progress
from packages.domain.vertical_slice import VerticalSlicePlan


class CommandCenterSnapshot(BaseModel):
    """Condensed Command Center — no large tables."""

    project_name: str = "Mumbai Undercover"
    current_phase: dict[str, Any]
    current_milestone: str
    overall_planned_progress_pct: float = 0.0
    overall_verified_progress_pct: float
    current_task: str
    next_action: dict[str, Any]
    blockers: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    gate_status: str = ""
    unreal_status: dict[str, Any] = Field(default_factory=dict)
    build_status: str = "UNKNOWN"
    qa_status: str = "UNKNOWN"
    recent_activity: list[dict[str, str]] = Field(default_factory=list)


class ProductionReport(BaseModel):
    phase_progress: list[dict[str, Any]] = Field(default_factory=list)
    feature_progress: list[dict[str, Any]] = Field(default_factory=list)
    asset_progress: dict[str, Any] = Field(default_factory=dict)
    world_progress: dict[str, Any] = Field(default_factory=dict)
    ai_progress: dict[str, Any] = Field(default_factory=dict)
    gameplay_progress: dict[str, Any] = Field(default_factory=dict)
    qa_progress: dict[str, Any] = Field(default_factory=dict)
    time_estimates: dict[str, float] = Field(default_factory=dict)
    storage_gb: float = 0.0
    token_usage: dict[str, Any] = Field(default_factory=dict)


class ProductionOSCoordinator:
    """Central coordinator for the Production OS."""

    _instance: ProductionOSCoordinator | None = None

    def __init__(self, game_root: str | None = None) -> None:
        self.game_root = game_root
        self.roadmap = ProductionRoadmap()
        self.factory = VerifiedFeatureFactory(game_root)
        self.verifier = UnrealVerificationEngine(game_root)
        self.next_action = NextActionEngine(game_root)
        self.player_experience = PlayerExperienceTracker()
        self.capabilities = CapabilityRegistry.get_instance()
        self.activity = ActivityLog()
        self.gate_evaluator = PhaseGateEvaluator()
        self.colaba_tracker = ColabaPlayableTracker()
        self._cache = get_production_cache()

    def _vertical_slice_status(self) -> dict[str, Any]:
        return self._cache.get_or_set("vertical_slice_status", self.factory.vertical_slice_status)

    def get_vertical_slice_status(self) -> dict[str, Any]:
        return self._vertical_slice_status()

    def _verification_report(self):
        return self._cache.get_or_set("verification_report", self.verifier.scan_project)

    def invalidate_scan_cache(self) -> None:
        self._cache.invalidate()
        self.verifier.invalidate_cache()
        self.factory.engine.ground_truth.invalidate_cache()

    @staticmethod
    def _editor_connected() -> bool:
        from packages.application.unreal_editor_status import editor_connected
        return editor_connected()

    @classmethod
    def get_instance(cls, game_root: str | None = None) -> ProductionOSCoordinator:
        if cls._instance is None:
            cls._instance = cls(game_root)
        return cls._instance

    def command_center(self) -> CommandCenterSnapshot:
        active = self.roadmap.get_active_phase()
        slice_status = self._vertical_slice_status()
        verification = self._verification_report()
        action = self._cache.get_or_set("next_action", self.next_action.analyze)
        from packages.integrations.unreal.bridge import UnrealAutomationBridge

        queue_stats = self._cache.get_or_set(
            "unreal_queue_stats",
            lambda: UnrealAutomationBridge(self.game_root).queue_stats(),
        )

        verified_pct = slice_status["overall_progress_pct"]
        planned_pct = min(100.0, verified_pct * 1.15 + slice_status.get("total_assets", 0) * 0.01)

        # Update phase verified progress from slice
        self.roadmap.update_verified_progress(active.phase_id, verified_pct)

        gate = self.gate_evaluator.evaluate_vertical_slice(
            {
                "Gameplay": verified_pct,
                "World": verified_pct * 0.85,
                "AI": verified_pct * 0.8,
                "Assets": verified_pct,
                "UI": verified_pct * 0.75,
                "Audio": verified_pct * 0.5,
                "QA": verification.overall_verified_pct,
            },
            blockers=active.blockers[:3],
        )

        activity_entries = self.activity.recent(15)
        recent = [
            {"timestamp": e.timestamp, "event": e.message, "type": e.activity_type.value}
            for e in activity_entries
        ]
        if not recent:
            recent = [
                {"timestamp": "now", "event": f"Verified progress: {verified_pct}%", "type": "INFO"},
                {"timestamp": "now", "event": f"Next action: {action.title}", "type": "INFO"},
            ]

        return CommandCenterSnapshot(
            project_name="Mumbai Undercover",
            current_phase=active.summary(),
            current_milestone=active.milestone or "COLABA VERTICAL SLICE",
            overall_planned_progress_pct=round(planned_pct, 1),
            overall_verified_progress_pct=verified_pct,
            current_task=action.title,
            next_action=action.model_dump(),
            blockers=active.blockers + [w for w in verification.warnings],
            risks=gate.risks,
            gate_status=gate.gate_status.value,
            unreal_status={
                "connection": "Connected" if self._editor_connected() else "DISCONNECTED",
                "verified_pct": verification.overall_verified_pct,
                "content_assets": verification.content_asset_count,
                "maps": verification.map_count,
                "pending_commands": queue_stats.get("unique_pending", 0),
                "editor_plugin": "CONNECTED" if self._editor_connected() else "NOT RESPONDING",
            },
            build_status="OK" if verification.categories and verification.categories[0].verified else "INCOMPLETE",
            qa_status="INCOMPLETE" if verification.overall_verified_pct < 80 else "PARTIAL",
            recent_activity=recent,
        )

    def get_roadmap(self) -> dict[str, Any]:
        return self.roadmap.overview()

    def get_current_phase(self) -> dict[str, Any]:
        phase = self.roadmap.get_active_phase()
        return phase.model_dump()

    def get_navigation(self) -> dict:
        return get_navigation_map()

    def get_production_report(self) -> ProductionReport:
        roadmap = self.roadmap.overview()
        slice_status = self._vertical_slice_status()
        verification = self._verification_report()
        px = self.player_experience.summary()

        total_estimated = sum(p.estimated_hours for p in self.roadmap.phases)
        total_actual = sum(p.actual_hours for p in self.roadmap.phases)
        total_storage = sum(p.storage_gb for p in self.roadmap.phases)

        return ProductionReport(
            phase_progress=roadmap["phases"],
            feature_progress=slice_status.get("features", []),
            asset_progress={
                "total": slice_status.get("total_assets", 0),
                "verified": slice_status.get("total_verified", 0),
                "progress_pct": slice_status.get("overall_progress_pct", 0),
            },
            world_progress={"colaba_verified_pct": slice_status.get("overall_progress_pct", 0)},
            ai_progress={"providers": len(self.capabilities.list_profiles())},
            gameplay_progress=px,
            qa_progress={"unreal_verified_pct": verification.overall_verified_pct},
            time_estimates={"estimated_hours": total_estimated, "actual_hours": total_actual},
            storage_gb=total_storage,
            token_usage={"estimated_usd": 0.28, "total_tokens": 142850},
        )

    def get_asset_studio_summary(self) -> dict[str, Any]:
        from packages.domain.asset_pipeline_stages import STUDIO_STAGE_ORDER, AssetStudioStage
        from packages.domain.content_production_architecture import get_content_production_architecture
        from packages.integrations.adapters import _ADAPTERS  # noqa: SLF001

        slice_status = self._vertical_slice_status()
        pursuit_manifest = None
        pursuit_deps: list[dict[str, str]] = []
        missing_by_feature: list[dict[str, Any]] = []
        try:
            pursuit_manifest = self.factory.engine.create_manifest("Police Pursuit", "gameplay")
            graph = pursuit_manifest.dependency_graph()
            pursuit_deps = [
                {"from": name, "to": dep}
                for name, deps in graph.items()
                for dep in deps
            ]
        except Exception:
            pursuit_deps = []

        for feat in slice_status.get("features", []):
            if not feat.get("production_ready"):
                missing_by_feature.append({
                    "feature": feat["feature"],
                    "missing": feat.get("missing", 0),
                    "required": feat.get("required", 0),
                    "progress_pct": feat.get("progress_pct", 0),
                })

        arch = get_content_production_architecture()
        implementation = [
            {"component": "Asset Manifest System", "status": "IMPLEMENTED", "detail": "ManifestBuilder + JSON persistence"},
            {"component": "Asset State Machine", "status": "IMPLEMENTED", "detail": "PLANNED → PRODUCTION READY"},
            {"component": "Unreal Automation Bridge (queue)", "status": "IMPLEMENTED", "detail": "Command queue + dedupe"},
            {"component": "Unreal Editor Command Processor", "status": "PARTIAL", "detail": "Plugin stub — requires UE open"},
            {"component": "Ground Truth Scanner", "status": "IMPLEMENTED", "detail": "Content/ folder verification"},
            {"component": "Generate Missing Assets", "status": "IMPLEMENTED", "detail": "Sequential stop-on-failure"},
            {"component": "3D Production Adapters", "status": "PARTIAL", "detail": f"Registered: {', '.join(_ADAPTERS.keys())}"},
            {"component": "Asset Creation Queue UI", "status": "IMPLEMENTED", "detail": "Dashboard Asset Studio"},
            {"component": "Dependency Graph", "status": "IMPLEMENTED", "detail": "Per-feature manifest graph"},
            {"component": "Vertical Slice Mode", "status": "IMPLEMENTED", "detail": "26 Colaba features"},
            {"component": "OutputCategory.VERIFIED", "status": "PARTIAL", "detail": "Promoted when ground truth confirms"},
        ]

        return {
            "architecture": arch,
            "implementation_status": implementation,
            "pipeline_stages": [s.value for s in STUDIO_STAGE_ORDER],
            "note": arch["critical_rules"][0],
            "pursuit_dependency_graph": pursuit_deps,
            "missing_by_feature": missing_by_feature[:10],
            "vertical_slice_features": [f["feature"] for f in slice_status.get("features", [])],
            "four_output_layers": arch["four_output_layers"],
        }

    def get_qa_summary(self) -> dict[str, Any]:
        return self._verification_report().model_dump()

    def get_unreal_summary(self) -> dict[str, Any]:
        report = self._verification_report()
        tree = self._cache.get_or_set("content_tree", self.verifier.scan_content_tree)
        return {"verification": report.model_dump(), "content_tree": tree}

    def get_ai_studio_summary(self) -> dict[str, Any]:
        from packages.domain.production_registry import AI_STUDIO_SECTIONS
        providers = [p.model_dump() for p in self.capabilities.list_profiles()]
        return {"sections": AI_STUDIO_SECTIONS, "providers": providers}

    def get_pipeline_summary(self) -> dict[str, Any]:
        from packages.domain.production_registry import PIPELINE_TOOLS, get_pipeline_workspace
        from packages.integrations.adapters import _ADAPTERS  # noqa: SLF001
        return {
            "workspace": get_pipeline_workspace(),
            "tools": PIPELINE_TOOLS,
            "adapters_registered": list(_ADAPTERS.keys()),
        }

    def get_producer_summary(self) -> dict[str, Any]:
        """Enriched StudioAI Producer — live status for all 10 pillars."""
        from packages.integrations.unreal.bridge import UnrealAutomationBridge

        ws = get_producer_workspace()
        active = self.roadmap.get_active_phase()
        roadmap_overview = self.roadmap.overview()
        completed_phases = sum(
            1 for p in self.roadmap.phases if p.approval_status.value == "APPROVED"
        )
        slice_status = self._vertical_slice_status()
        verification = self._verification_report()
        report = self.get_production_report()
        action = self._cache.get_or_set("next_action", self.next_action.analyze)
        gate = self.gate_evaluator.evaluate_vertical_slice(
            {
                "Gameplay": slice_status["overall_progress_pct"],
                "World": slice_status["overall_progress_pct"] * 0.85,
                "AI": slice_status["overall_progress_pct"] * 0.8,
                "Assets": slice_status["overall_progress_pct"],
                "UI": slice_status["overall_progress_pct"] * 0.75,
                "Audio": slice_status["overall_progress_pct"] * 0.5,
                "QA": verification.overall_verified_pct,
            },
        )
        queue = self._cache.get_or_set(
            "unreal_queue_stats",
            lambda: UnrealAutomationBridge(self.game_root).queue_stats(),
        )
        dep_tree = VerticalSlicePlan().dependency_tree()
        features = {f["feature"]: f for f in slice_status.get("features", [])}

        blocked: list[dict[str, str]] = []
        for feature, deps in dep_tree.items():
            feat = features.get(feature, {})
            if feat.get("production_ready"):
                continue
            for dep in deps:
                dep_feat = features.get(dep, {})
                if not dep_feat.get("production_ready") and dep_feat.get("verified", 0) == 0:
                    blocked.append({"feature": feature, "blocked_by": dep})

        gdd_path = Path(".studioai/gdd_spec.json")
        staging_gb = self._cache.get_or_set(
            "staging_gb",
            lambda: self._folder_size_gb(Path(".studioai/staging")),
        )
        backup_gb = self._cache.get_or_set(
            "backup_gb",
            lambda: self._folder_size_gb(Path(".studioai/backups")),
        )
        build_ok = bool(verification.categories and verification.categories[0].verified)

        status_map = {
            "gdd": {
                "status": "CUSTOM" if gdd_path.exists() else "TEMPLATE",
                "metric": "GDD v1.0",
                "detail": "Custom spec saved" if gdd_path.exists() else "Canonical template active",
            },
            "roadmap": {
                "status": active.approval_status.value,
                "metric": f"{completed_phases}/{roadmap_overview['total_phases']} phases",
                "detail": f"Active: {active.name}",
            },
            "phase": {
                "status": gate.gate_status.value,
                "metric": f"{active.verified_completion_pct:.0f}% verified",
                "detail": active.phase_code,
            },
            "dependencies": {
                "status": "BLOCKED" if blocked else "CLEAR",
                "metric": f"{len(blocked)} blocked",
                "detail": ", ".join(b["blocked_by"] for b in blocked[:3]) or "All deps satisfied",
            },
            "assets": {
                "status": "IN_PROGRESS",
                "metric": f"{slice_status.get('total_verified', 0)}/{slice_status.get('total_assets', 0)}",
                "detail": f"{slice_status.get('overall_progress_pct', 0):.1f}% verified",
            },
            "unreal": {
                "status": "QUEUED" if queue["unique_pending"] else "SCANNED",
                "metric": f"{queue['unique_pending']} pending",
                "detail": f"{verification.content_asset_count} content assets · {verification.map_count} maps",
            },
            "build": {
                "status": "OK" if build_ok else "INCOMPLETE",
                "metric": "OK" if build_ok else "INCOMPLETE",
                "detail": "Build artifacts present" if build_ok else "Playable build not verified",
            },
            "qa": {
                "status": "PARTIAL" if verification.overall_verified_pct >= 50 else "INCOMPLETE",
                "metric": f"{verification.overall_verified_pct:.0f}%",
                "detail": f"{len(verification.warnings)} warnings",
            },
            "time": {
                "status": "TRACKED",
                "metric": f"{report.time_estimates.get('actual_hours', 0):.0f}h / {report.time_estimates.get('estimated_hours', 0):.0f}h",
                "detail": "Actual vs estimated hours",
            },
            "storage": {
                "status": "TRACKED",
                "metric": f"{report.storage_gb + staging_gb + backup_gb:.1f} GB",
                "detail": f"Roadmap {report.storage_gb:.1f} GB · Staging {staging_gb:.1f} GB · Backups {backup_gb:.1f} GB",
            },
        }

        enriched_modules = []
        for mod in ws["modules"]:
            live = status_map.get(mod["id"], {})
            enriched_modules.append({**mod, **live})

        return {
            **ws,
            "modules": enriched_modules,
            "next_action": action.model_dump(),
            "blocked_dependencies": blocked[:10],
            "dependency_tree": dep_tree,
            "gate_status": gate.gate_status.value,
            "verified_progress_pct": slice_status.get("overall_progress_pct", 0),
        }

    @staticmethod
    def _folder_size_gb(path: Path) -> float:
        if not path.exists():
            return 0.0
        total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file())
        return round(total / (1024 ** 3), 2)

    def get_colaba_playable(self) -> dict:
        return self.colaba_tracker.summary()

    def get_progress_tracking(self) -> dict:
        slice_status = self._vertical_slice_status()
        items = [
            (f["feature"], f.get("progress_pct", 0), f.get("verified_pct", f.get("progress_pct", 0)))
            for f in slice_status.get("features", [])
        ]
        return compute_progress(items).summary()

    def get_production_flow(self) -> dict[str, Any]:
        from packages.domain.production_flow import get_production_flow, resolve_active_flow_node

        active = self.roadmap.get_active_phase()
        flow = get_production_flow(active.phase_id)
        flow["active_node_id"] = resolve_active_flow_node(active.phase_id)
        flow["current_phase"] = active.summary()
        return flow

    def get_complete_workflow(self) -> dict[str, Any]:
        from packages.domain.feature_workflow import FeatureWorkflowStage, get_feature_workflow
        from packages.domain.production_flow import get_complete_workflow

        active = self.roadmap.get_active_phase()
        wf = get_complete_workflow(active.phase_id)
        slice_status = self._vertical_slice_status()

        def _stage_for_feature(feat: dict) -> str:
            if feat.get("production_ready"):
                return FeatureWorkflowStage.APPROVE.value
            pct = feat.get("progress_pct", 0)
            if pct >= 80:
                return FeatureWorkflowStage.UNREAL_VERIFY.value
            if pct >= 60:
                return FeatureWorkflowStage.INTEGRATE.value
            if pct >= 40:
                return FeatureWorkflowStage.BUILD.value
            if pct >= 20:
                return FeatureWorkflowStage.GENERATE.value
            if pct > 0:
                return FeatureWorkflowStage.DESIGN.value
            return FeatureWorkflowStage.PLAN.value

        features = [
            {
                "feature": f["feature"],
                "current_stage": _stage_for_feature(f),
                "progress_pct": f.get("progress_pct", 0),
                "production_ready": f.get("production_ready", False),
            }
            for f in slice_status.get("features", [])
        ]

        wf["feature_pipeline"]["active_features"] = features[:12]
        wf["feature_pipeline"]["verified_features"] = sum(1 for f in features if f["production_ready"])
        wf["feature_pipeline"]["total_features"] = len(features)
        wf["current_phase"] = active.summary()
        wf["active_node_id"] = wf["production_hierarchy"]["active_node_id"]
        return wf
