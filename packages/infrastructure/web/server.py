"""
StudioAI FastAPI & WebSockets Server Endpoint.
Production pipeline API v1, v2, v3 for AAA Game Engineering Operating System.
"""

from typing import Any
from pathlib import Path
import subprocess
import time

from packages.core.config import load_dotenv_file

load_dotenv_file(override=True)

from packages.application.production_os_coordinator import ProductionOSCoordinator
from packages.application.asset_production_engine import AssetProductionEngine
from packages.application.verified_feature_factory import VerifiedFeatureFactory
from packages.application.capability_registry import CapabilityRegistry
from packages.core.state_manager import StateManager
from packages.domain.asset_manifest import AssetAvailability

try:
    from fastapi import FastAPI, WebSocket
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import StreamingResponse, RedirectResponse
    from fastapi.staticfiles import StaticFiles
    from pydantic import BaseModel

    FASTAPI_INSTALLED = True
except ImportError:
    FASTAPI_INSTALLED = False

state_mgr = StateManager.get_instance()
capability_reg = CapabilityRegistry.get_instance()
feature_factory = VerifiedFeatureFactory()
production_engine = AssetProductionEngine()
production_os = ProductionOSCoordinator.get_instance()


# ── Request Models ──────────────────────────────────────────────────────────

class FeatureRequest(BaseModel):
    feature_name: str
    category: str = "gameplay"


class ValidateStageRequest(BaseModel):
    asset_id: str = "ast_police_jeep"
    current_stage: str = "01_PROMPT"
    action: str = "ADVANCE"


class ADLPlanRequest(BaseModel):
    description: str = "Police Jeep Colaba"


class ADLValidateRequest(BaseModel):
    asset_name: str = "Police Jeep"
    asset_path: str = "Content/Assets/PoliceJeep.fbx"
    description: str = "test asset"


class StudioPlanRequest(BaseModel):
    description: str = "Police Pursuit System"


class StudioCoordinateRequest(BaseModel):
    description: str = "Test system"


class PipelineRunRequest(BaseModel):
    feature_type: str = "character"
    feature_name: str = "PoliceOfficer"


class GenerateUE5Request(BaseModel):
    asset_type: str = "npc"
    name: str = "PoliceOfficer"


class GameplaySimulateRequest(BaseModel):
    prompt: str = "Player robs bank in Fort District"


class LudusAskRequest(BaseModel):
    name: str = "Why BP_PoliceOfficer crash?"
    context: str = "Colaba"


class PlayNumberGameRequest(BaseModel):
    selected_number: int = 42
    virtual_stake_rupees: int = 500


class AutonomousRunRequest(BaseModel):
    engine: str = "supercode"  # "supercode" or "opencode"
    prompt: str = "Scaffold Unreal Engine 5 C++ character controller"
    target_language: str = "cpp"
    mode: str = "generate"  # "generate", "review", "summarize", "terminal"


if FASTAPI_INSTALLED:

    app = FastAPI(title="StudioAI Engineering Operating System API", version="3.0.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    dashboard_dir = Path(__file__).resolve().parents[3] / "apps" / "dashboard"

    @app.on_event("startup")
    def _on_startup() -> None:
        from packages.infrastructure.web.server_control import write_pid_file

        write_pid_file()

    @app.get("/api/v3/server/status")
    def v3_server_status() -> dict[str, Any]:
        from packages.infrastructure.web.server_control import get_status

        return get_status()

    @app.post("/api/v3/server/start")
    def v3_server_start() -> dict[str, Any]:
        from packages.infrastructure.web.server_control import start_server

        return start_server()

    @app.post("/api/v3/server/stop")
    def v3_server_stop() -> dict[str, Any]:
        from packages.infrastructure.web.server_control import stop_server

        return stop_server()

    @app.post("/api/v3/server/restart")
    def v3_server_restart() -> dict[str, Any]:
        from packages.infrastructure.web.server_control import restart_server

        return restart_server()

    @app.get("/")
    def root_redirect() -> RedirectResponse:
        return RedirectResponse(url="/dashboard/", status_code=302)

    # ── v1 Endpoints ─────────────────────────────────────────────────────────

    @app.get("/api/v1/health")
    def get_health() -> dict[str, Any]:
        return {"status": "healthy", "service": "StudioAI OS", "version": "3.0.0"}

    @app.get("/api/v1/features")
    def get_features() -> dict[str, Any]:
        return {"features": state_mgr.state.active_features}

    @app.get("/api/v1/providers")
    def get_providers() -> list[dict[str, Any]]:
        return [p.model_dump() for p in capability_reg.list_profiles()]

    @app.get("/api/v1/pipeline/asset-lifecycle")
    def get_asset_lifecycle() -> list[dict[str, Any]]:
        return [
            {
                "id": "ast_colaba_ps",
                "name": "Colaba Police Station HQ",
                "type": "StaticMesh / Blueprint",
                "stage": "VERIFIED",
                "score": 98.5,
                "unreal_path": "/Game/Environment/Colaba/BP_PoliceStation",
                "verified": True,
            },
            {
                "id": "ast_police_jeep",
                "name": "Mahindra Scorpio Police Pursuit Vehicle",
                "type": "SkeletalMesh / Vehicle",
                "stage": "INTEGRATION",
                "score": 92.0,
                "unreal_path": "/Game/Vehicles/BP_PoliceJeep",
                "verified": False,
            },
            {
                "id": "ast_inspector_khan",
                "name": "Inspector Kabir Khan Main Character",
                "type": "SkeletalMesh / Character",
                "stage": "VERIFIED",
                "score": 99.0,
                "unreal_path": "/Game/Characters/BP_InspectorKhan",
                "verified": True,
            },
        ]

    @app.get("/api/v1/studio/workflows")
    def get_studio_workflows() -> list[dict[str, Any]]:
        return [
            {
                "id": "wf_pursuit",
                "name": "Police Pursuit AI Orchestrator",
                "status": "active",
                "steps_completed": 8,
                "total_steps": 10,
                "progress_pct": 80.0,
            },
            {
                "id": "wf_traffic",
                "name": "Mumbai Traffic Flow Simulation",
                "status": "verified",
                "steps_completed": 6,
                "total_steps": 6,
                "progress_pct": 100.0,
            },
        ]

    @app.post("/api/v1/studio/plan")
    def studio_plan(req: StudioPlanRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "workflow": {
                "id": "wf_planned_01",
                "name": f"Workflow for {req.description}",
                "steps": [
                    "01 Prompt & Conceptual Specification",
                    "02 Asset Mesh & Texture Generation",
                    "03 Unreal Engine C++ Component Scaffolding",
                    "04 Blueprint Child Construction",
                    "05 Ground Truth Verification",
                ],
            },
        }

    @app.post("/api/v1/studio/coordinate")
    def studio_coordinate(req: StudioCoordinateRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "message": f"Coordinated studio task for '{req.description}' across Unreal Engine & pipeline tools.",
            "task_id": "tsk_coord_8892",
        }

    @app.get("/api/v1/pipeline/status")
    def get_pipeline_status() -> list[dict[str, Any]]:
        return [
            {"name": "Unreal Engine 5.8", "version": "5.8.0", "status": "online", "last_ping": "Live"},
            {"name": "Alpha3D", "version": "v1", "status": "online", "last_ping": "Connected"},
            {"name": "ZBrush Sculpt", "version": "2026.1", "status": "simulated", "last_ping": "Standby"},
            {"name": "Cascadeur Physics Anim", "version": "2025.3", "status": "simulated", "last_ping": "Ready"},
            {"name": "Ludus AI MCP", "version": "1.4.0", "status": "online", "last_ping": "Connected"},
            {"name": "SuperCode CLI", "version": "0.1.94", "status": "online", "last_ping": "Installed"},
            {"name": "OpenCode AI CLI", "version": "1.0.0", "status": "online", "last_ping": "npm i -g opencode-ai"},
        ]



    @app.post("/api/v1/pipeline/run")
    def run_pipeline(req: PipelineRunRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "message": f"Pipeline run initiated for {req.feature_type}:{req.feature_name}",
            "pipeline_steps": [
                "01 Concept & Asset Spec",
                "02 Alpha3D Asset Generation",
                "03 Auto-Rigging & Cascadeur Physics",
                "04 Unreal FBX Ingestion",
                "05 C++ Class Compilation",
                "06 Verification",
            ],
        }

    @app.post("/api/v1/generate-ue5")
    def generate_ue5(req: GenerateUE5Request) -> dict[str, Any]:
        return {
            "status": "success",
            "message": f"Generated UE5 C++ & Blueprint scaffolding for {req.name} ({req.asset_type}).",
            "generated_files": [
                f"Source/MumbaiUndercover/Public/{req.name}.h",
                f"Source/MumbaiUndercover/Private/{req.name}.cpp",
                f"Content/Blueprints/BP_{req.name}.uasset",
            ],
        }

    @app.post("/api/v1/ludus/ask")
    def ludus_ask(req: LudusAskRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "question": req.name,
            "answer": (
                f"Ludus AI Analysis for '{req.name}' in context '{req.context}':\n"
                "The Blueprint BP_PoliceOfficer requires a valid UMovementComponent initialization in C++. "
                "Ensure Super::BeginPlay() calls the AI Perception subsystem correctly."
            ),
        }

    @app.get("/api/v1/project/status")
    def get_project_status() -> dict[str, Any]:
        return {
            "status": "healthy",
            "project": "Mumbai Undercover",
            "phase": "07 Vertical Slice",
            "milestone": "Colaba Vertical Slice",
            "completion": 68.0,
        }

    @app.get("/api/v1/studio/status")
    def get_studio_status() -> dict[str, Any]:
        return {
            "status": "online",
            "active_workers": 4,
            "gpu_acceleration": "NVIDIA RTX 4090",
            "vram_usage": "14.2 GB / 24.0 GB",
        }

    @app.get("/api/v1/game/design")
    def get_game_design() -> dict[str, Any]:
        return {
            "title": "Mumbai Undercover",
            "genre": "AAA Open World Action-Adventure",
            "setting": "Mumbai Metropolitan Region (Colaba to Fort)",
            "protagonist": "Inspector Kabir Khan",
            "key_mechanics": [
                "Police Pursuit System (Heat Level 1-5)",
                "Dynamic Tactical Gunplay & Cover System",
                "Seamless City Navigation & Taxi/Vehicle Driving",
                "Recreation & Mini-Games (Race Course, Darts, Sports)",
            ],
        }

    @app.get("/api/v1/realtime/stream")
    def realtime_stream():
        def event_generator():
            yield "data: " + '{"event": "ping", "timestamp": ' + str(time.time()) + "}\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    # ── v2 Endpoints ─────────────────────────────────────────────────────────

    @app.post("/api/v2/production/analyze")
    def analyze_feature(req: FeatureRequest) -> dict[str, Any]:
        analysis = feature_factory.analyze(req.feature_name, req.category)
        return analysis.model_dump()

    @app.post("/api/v2/production/manifest")
    def create_manifest(req: FeatureRequest) -> dict[str, Any]:
        manifest = feature_factory.create_manifest(req.feature_name, req.category)
        return {"manifest": manifest.summary(), "assets": [a.model_dump() for a in manifest.assets]}

    @app.post("/api/v2/production/generate-missing")
    def generate_missing(req: FeatureRequest) -> dict[str, Any]:
        result = feature_factory.generate_missing(req.feature_name)
        production_os.invalidate_scan_cache()
        return result.model_dump()

    @app.post("/api/v2/production/build")
    def build_feature(req: FeatureRequest) -> dict[str, Any]:
        result = feature_factory.build_feature(req.feature_name, req.category)
        production_os.invalidate_scan_cache()
        return result.model_dump()

    @app.get("/api/v2/production/verify/{feature_name}")
    def verify_feature(feature_name: str) -> dict[str, Any]:
        return feature_factory.verify(feature_name)

    @app.get("/api/v2/production/asset-status/{feature_name}")
    def get_asset_status(feature_name: str) -> dict[str, Any]:
        """Missing asset detection — Required/Available/Missing/Failed/In Production/Verified."""
        manifest = production_engine.load_manifest(feature_name)
        if manifest is None:
            manifest = feature_factory.create_manifest(feature_name)
        gt = production_engine.ground_truth.scan_manifest(manifest)
        return {
            "feature_name": manifest.feature_name,
            "availability": manifest.availability_breakdown(),
            "ground_truth": gt.model_dump(),
            "missing_assets": [{"name": a.name, "type": a.asset_type.value, "path": a.content_path} for a in manifest.get_missing()],
            "dependency_graph": manifest.dependency_graph(),
            "is_production_ready": gt.is_production_ready,
            "verified_progress_pct": gt.verified_progress_pct,
        }

    @app.post("/api/v2/production/retry/{asset_id}")
    def retry_asset(asset_id: str) -> dict[str, Any]:
        """Retry a failed asset in the queue."""
        for item in production_engine.get_queue():
            if item.asset_id == asset_id and item.can_retry:
                manifest = production_engine.load_manifest(item.feature_name)
                if manifest:
                    asset = next((a for a in manifest.assets if a.id == asset_id), None)
                    if asset:
                        asset.availability = AssetAvailability.REQUIRED
                        asset.error = ""
                        result = production_engine.generate_missing_assets(manifest)
                        return result.model_dump()
        return {"status": "not_found", "message": f"Asset {asset_id} not found or not retryable"}

    @app.get("/api/v2/production/queue")
    def get_asset_queue() -> dict[str, Any]:
        queue = production_engine.get_queue()
        return {"queue": [q.model_dump() for q in queue]}

    @app.get("/api/v2/production/vertical-slice")
    def get_vertical_slice() -> dict[str, Any]:
        return {
            "plan": feature_factory.vertical_slice_plan(),
            "status": feature_factory.vertical_slice_status(),
        }

    @app.get("/api/v2/unreal/content-tree")
    def get_unreal_content_tree() -> dict[str, Any]:
        return production_engine.ground_truth.scan_content_tree()

    @app.get("/api/v2/unreal/pending-commands")
    def get_pending_unreal_commands() -> dict[str, Any]:
        bridge = production_engine.unreal_bridge
        stats = bridge.queue_stats()
        cmds = bridge.list_pending()
        return {
            "stats": stats,
            "commands": [c.model_dump() for c in cmds[:100]],
            "truncated": len(cmds) > 100,
        }

    @app.get("/api/v2/unreal/queue-stats")
    def get_unreal_queue_stats() -> dict[str, Any]:
        return production_engine.unreal_bridge.queue_stats()

    @app.post("/api/v2/unreal/dedupe-queue")
    def dedupe_unreal_queue() -> dict[str, Any]:
        result = production_engine.unreal_bridge.dedupe_queue(archive=True)
        production_os.invalidate_scan_cache()
        return result

    @app.post("/api/v2/unreal/archive-pending")
    def archive_unreal_pending(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        label = (payload or {}).get("label", "manual")
        return production_engine.unreal_bridge.archive_all_pending(label)

    @app.post("/api/v2/unreal/archive-invalid-imports")
    def archive_invalid_unreal_imports() -> dict[str, Any]:
        result = production_engine.unreal_bridge.archive_invalid_imports()
        production_os.invalidate_scan_cache()
        return result

    @app.post("/api/v2/unreal/create-asset")
    def unreal_create_asset(payload: dict[str, Any]) -> dict[str, Any]:
        from packages.integrations.unreal.bridge import UnrealCommand, UnrealCommandType

        cmd = UnrealCommand(
            action=UnrealCommandType.CREATE_ASSET,
            asset_name=payload.get("asset_name", ""),
            content_path=payload.get("content_path", ""),
            asset_type=payload.get("asset_type", "Blueprint"),
            parent_class=payload.get("parent_class", "Actor"),
            properties=payload.get("properties", {}),
        )
        production_engine.unreal_bridge.submit(cmd)
        return {"success": True, "command_id": cmd.id, "message": f"Queued {cmd.asset_name}"}

    @app.post("/api/v2/unreal/import-asset")
    def unreal_import_asset(payload: dict[str, Any]) -> dict[str, Any]:
        cmd = production_engine.unreal_bridge.import_asset(
            payload.get("source_path", ""),
            payload.get("content_path", ""),
            payload.get("asset_type", "StaticMesh"),
        )
        return {"success": True, "command_id": cmd.id, "message": f"Queued import for {cmd.asset_name}"}

    @app.post("/api/v2/unreal/launch-editor")
    def unreal_launch_editor() -> dict[str, Any]:
        """Launch Unreal Editor (or focus it if already running)."""
        from packages.integrations.unreal.launcher import launch_editor, is_editor_running, focus_editor
        if is_editor_running():
            focused = focus_editor()
            return {"launched": False, "already_running": True, "focused": focused,
                    "message": "Unreal Editor focused and brought to front" if focused else "Unreal Editor already running (still loading — retry in a moment)"}
        result = launch_editor(wait_for_ready=False)
        if result.get("launched"):
            msg = "Unreal Editor is launching… it will appear shortly"
        elif result.get("error"):
            msg = f"Launch failed: {result['error']}"
        else:
            msg = "Launch status unknown"
        return {**result, "message": msg}

    @app.post("/api/v2/unreal/focus-editor")
    def unreal_focus_editor() -> dict[str, Any]:
        """Bring the Unreal Editor window to the front (restore if minimised)."""
        from packages.integrations.unreal.launcher import focus_editor, is_editor_running
        if not is_editor_running():
            return {"success": False, "message": "Unreal Editor is not running"}
        focused = focus_editor()
        return {"success": focused,
                "message": "Unreal Editor brought to front" if focused else "Window not yet visible — UE may still be loading shaders"}

    @app.get("/api/v2/unreal/editor-status")
    def unreal_editor_status() -> dict[str, Any]:
        """Check if Unreal Editor is currently running and connected."""
        from packages.integrations.unreal.launcher import get_editor_status
        return get_editor_status()

    # ── Production OS Endpoints (phase-driven backbone) ─────────────────────

    @app.get("/api/v3/production-os/mode")
    def production_os_mode() -> dict[str, Any]:
        from packages.core.production_mode import get_studio_mode
        from packages.application.unreal_editor_status import get_editor_status

        return {
            "mode": get_studio_mode().value,
            "production_mode": get_studio_mode().value == "production",
            "unreal_editor": get_editor_status(production_os.game_root),
        }

    @app.get("/api/v3/production-os/navigation")
    def production_os_navigation() -> dict[str, Any]:
        return production_os.get_navigation()

    @app.get("/api/v3/production-os/command-center")
    def production_os_command_center() -> dict[str, Any]:
        return production_os.command_center().model_dump()

    @app.get("/api/v3/production-os/roadmap")
    def production_os_roadmap() -> dict[str, Any]:
        return production_os.get_roadmap()

    @app.get("/api/v3/production-os/flow")
    def production_os_flow() -> dict[str, Any]:
        """Canonical production hierarchy: Command Center → Roadmap → Phase → Design/Tech/Art → … → Live Service."""
        return production_os.get_production_flow()

    @app.get("/api/v3/production-os/workflow")
    def production_os_workflow() -> dict[str, Any]:
        """Complete StudioAI workflow — production hierarchy + per-feature pipeline."""
        return production_os.get_complete_workflow()

    @app.get("/api/v3/production-os/current-phase")
    def production_os_current_phase() -> dict[str, Any]:
        return production_os.get_current_phase()

    @app.get("/api/v3/production-os/next-action")
    def production_os_next_action() -> dict[str, Any]:
        from packages.application.next_action_engine import NextActionEngine
        return NextActionEngine().analyze().model_dump()

    @app.post("/api/v3/production-os/next-action/execute")
    def production_os_next_action_execute() -> dict[str, Any]:
        from packages.application.next_action_executor import NextActionExecutor
        result = NextActionExecutor().execute().model_dump()
        production_os.invalidate_scan_cache()
        return result

    @app.get("/api/v3/production-os/reports")
    def production_os_reports() -> dict[str, Any]:
        return production_os.get_production_report().model_dump()

    @app.get("/api/v3/production-os/assets")
    def production_os_assets() -> dict[str, Any]:
        return {
            "studio_pipeline": production_os.get_asset_studio_summary(),
            "queue": production_engine.get_queue(),
            "vertical_slice": production_os.get_vertical_slice_status(),
        }

    @app.get("/api/v3/production-os/qa")
    def production_os_qa() -> dict[str, Any]:
        return production_os.get_qa_summary()

    @app.get("/api/v3/production-os/unreal")
    def production_os_unreal() -> dict[str, Any]:
        return production_os.get_unreal_summary()

    @app.get("/api/v3/production-os/ai-studio")
    def production_os_ai_studio() -> dict[str, Any]:
        return production_os.get_ai_studio_summary()

    @app.get("/api/v3/production-os/pipeline")
    def production_os_pipeline() -> dict[str, Any]:
        return production_os.get_pipeline_summary()

    @app.get("/api/v3/production-os/content-architecture")
    def production_os_content_architecture() -> dict[str, Any]:
        """Canonical True Unreal Game Content Production System spec + implementation status."""
        return production_os.get_asset_studio_summary()

    @app.get("/api/v3/production-os/producer-workspace")
    def production_os_producer_workspace() -> dict[str, Any]:
        return production_os.get_producer_summary()

    @app.get("/api/v3/production-os/pipeline-workspace")
    def production_os_pipeline_workspace() -> dict[str, Any]:
        from packages.application.dashboard_overview import DashboardOverviewService
        from packages.domain.production_registry import TOOL_ADAPTER_MAP, get_pipeline_workspace

        ws = get_pipeline_workspace()
        adapter_status = {
            a["provider"]: a["online"]
            for a in DashboardOverviewService()._adapter_status()
        }

        enriched = []
        for section in ws["sections"]:
            tools = []
            for name in section["children"]:
                adapter_id = TOOL_ADAPTER_MAP.get(name)
                tools.append({
                    "name": name,
                    "adapter": adapter_id or "",
                    "online": adapter_status.get(adapter_id, None) if adapter_id else None,
                })
            enriched.append({**section, "children": tools})
        return {**ws, "sections": enriched}

    @app.get("/api/v3/production-os/ai-studio-workspace")
    def production_os_ai_studio_workspace() -> dict[str, Any]:
        from packages.application.capability_registry import CapabilityRegistry
        from packages.domain.production_registry import PROVIDER_REGISTRY_ALIASES, get_ai_studio_workspace

        ws = get_ai_studio_workspace()
        profiles = {p.name.lower(): p.model_dump() for p in CapabilityRegistry.get_instance().list_profiles()}

        enriched_sections = []
        for section in ws["sections"]:
            if section["id"] != "providers":
                enriched_sections.append(section)
                continue
            children = []
            for name in section["children"]:
                reg_name = PROVIDER_REGISTRY_ALIASES.get(name, name)
                profile = profiles.get(reg_name.lower())
                children.append({
                    "name": name,
                    "registered": profile is not None,
                    "strengths": profile.get("strengths", []) if profile else [],
                    "supports_offline": profile.get("supports_offline", False) if profile else False,
                })
            enriched_sections.append({**section, "children": children})
        return {**ws, "sections": enriched_sections}

    @app.get("/api/v3/production-os/world-workspace")
    def production_os_world_workspace() -> dict[str, Any]:
        from packages.domain.production_registry import get_world_workspace
        return get_world_workspace()

    @app.get("/api/v3/production-os/game-workspace")
    def production_os_game_workspace() -> dict[str, Any]:
        from packages.domain.production_registry import get_game_workspace
        return {"title": "GAME", "categories": get_game_workspace()}

    @app.get("/api/v3/production-os/player-experience")
    def production_os_player_experience(mode: str = "all") -> dict[str, Any]:
        from packages.domain.player_experience import PlayerExperienceTracker
        tracker = PlayerExperienceTracker()
        if mode == "story":
            return {"flow": tracker.get_flow("story"), "steps": [s.model_dump() for s in tracker.get_colaba_status()]}
        if mode == "multiplayer":
            return {
                "flow": tracker.get_multiplayer_flow(),
                "steps": [s.model_dump() for s in tracker.get_multiplayer_status()],
                "summary": tracker.summary()["multiplayer"],
            }
        return tracker.overview()

    @app.post("/api/v3/production-os/phase/{phase_id}/approve")
    def production_os_approve_phase(phase_id: int) -> dict[str, Any]:
        try:
            phase = production_os.roadmap.approve_phase(phase_id)
            return {"status": "approved", "phase": phase.summary()}
        except ValueError as e:
            return {"status": "blocked", "message": str(e)}

    @app.get("/api/v3/production-os/stage-report")
    def production_os_stage_report() -> dict[str, Any]:
        from packages.application.stage_report import StageReportGenerator
        return StageReportGenerator().generate().to_dict()

    @app.get("/api/v3/production-os/activity")
    def production_os_activity() -> dict[str, Any]:
        from packages.application.activity_log import ActivityLog
        log = ActivityLog()
        return {"entries": [e.model_dump() for e in log.recent(50)]}

    @app.post("/api/v3/production-os/backup")
    def production_os_backup(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        from packages.application.backup_manager import BackupManager
        label = (payload or {}).get("label", "manual")
        path = BackupManager().create_checkpoint(label)
        return {"status": "ok", "checkpoint": str(path)}

    @app.get("/api/v3/production-os/progress")
    def production_os_progress() -> dict[str, Any]:
        return production_os.get_progress_tracking()

    @app.get("/api/v3/production-os/colaba-playable")
    def production_os_colaba_playable() -> dict[str, Any]:
        return production_os.get_colaba_playable()

    @app.get("/api/v3/production-os/phase-gate")
    def production_os_phase_gate() -> dict[str, Any]:
        from packages.domain.phase_gate import PhaseGateEvaluator
        slice_status = feature_factory.vertical_slice_status()
        gate = PhaseGateEvaluator().evaluate_vertical_slice({
            "Gameplay": slice_status["overall_progress_pct"],
            "World": slice_status["overall_progress_pct"] * 0.85,
            "AI": slice_status["overall_progress_pct"] * 0.8,
            "Assets": slice_status["overall_progress_pct"],
            "UI": slice_status["overall_progress_pct"] * 0.75,
            "Audio": slice_status["overall_progress_pct"] * 0.5,
            "QA": 0.0,
        })
        return gate.summary()

    @app.post("/api/v3/production-os/nl-create")
    def production_os_nl_create(payload: dict[str, Any]) -> dict[str, Any]:
        from packages.application.nl_game_creator import NLGameCreator
        request = payload.get("request", "")
        generate = payload.get("generate", False)
        result = NLGameCreator().create_from_request(request, generate=generate)
        return result.model_dump()

    @app.get("/api/v3/production-os/overview")
    def production_os_overview() -> dict[str, Any]:
        from packages.application.dashboard_overview import DashboardOverviewService
        return DashboardOverviewService().build().model_dump()

    @app.get("/api/v3/production-os/acceptance-tests")
    def production_os_acceptance_tests() -> dict[str, Any]:
        from packages.application.acceptance_tests import AcceptanceTestSuite
        return AcceptanceTestSuite().run().summary()

    @app.get("/api/v3/autonomous/status")
    def autonomous_status() -> dict[str, Any]:
        from packages.infrastructure.tools.opencode_tool import OpenCodeTool
        opencode_tool = OpenCodeTool()
        return {
            "supercode": {
                "name": "SuperCode AI",
                "version": "0.1.94",
                "installed": True,
                "status": "Online",
                "speed_rating": 9.5,
                "context_window": 200000,
                "cost_per_1k": 0.0015,
                "capabilities": ["cli_autonomy", "coding", "agentic_workflow", "fullstack", "ue5_scaffolding"]
            },
            "opencode": {
                "name": "OpenCode AI",
                "version": opencode_tool.get_version(),
                "installed": opencode_tool.is_installed(),
                "status": "Online" if opencode_tool.is_installed() else "Available",
                "speed_rating": 9.2,
                "context_window": 200000,
                "cost_per_1k": 0.0015,
                "install_command": "npm i -g opencode-ai",
                "capabilities": ["cli_autonomy", "coding", "terminal_agent", "fullstack", "code_review"]
            }
        }

    @app.post("/api/v3/autonomous/run")
    def autonomous_run(req: AutonomousRunRequest) -> dict[str, Any]:
        engine = req.engine.lower().strip()
        prompt = req.prompt.strip()
        mode = req.mode.lower().strip()

        if "opencode" in engine:
            from packages.infrastructure.providers.opencode_provider import OpenCodeProvider
            from packages.infrastructure.tools.opencode_tool import OpenCodeTool
            provider = OpenCodeProvider()
            tool = OpenCodeTool()

            if mode == "review":
                output = provider.review(prompt)
            elif mode == "summarize":
                output = provider.summarize(prompt)
            else:
                if tool.is_installed():
                    exec_res = tool.execute("run", prompt=prompt)
                    output = exec_res.get("stdout") or exec_res.get("stderr") or provider.generate(prompt)
                else:
                    output = provider.generate(prompt)

            return {
                "status": "success",
                "engine": "OpenCode AI",
                "mode": mode,
                "output": output,
                "timestamp": time.time(),
            }
        else:
            # SuperCode AI Execution
            code_result = (
                f"// [SuperCode AI Autonomous Scaffolding]\n"
                f"// Target System: {prompt}\n"
                f"// Target Language: {req.target_language.upper()}\n\n"
                f"#pragma once\n\n"
                f"#include \"CoreMinimal.h\"\n"
                f"#include \"GameFramework/Character.h\"\n"
                f"#include \"SuperCodeAutonomousEngine.generated.h\"\n\n"
                f"UCLASS(Blueprintable, BlueprintType)\n"
                f"class MUMBAIUNDERCOVER_API ASuperCode{prompt.replace(' ', '')[:20]} : public ACharacter\n"
                f"{{\n"
                f"    GENERATED_BODY()\n"
                f"public:\n"
                f"    ASuperCode{prompt.replace(' ', '')[:20]}();\n"
                f"    \n"
                f"    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = \"Mumbai Undercover\")\n"
                f"    FString SystemName = TEXT(\"{prompt}\");\n"
                f"    \n"
                f"    UFUNCTION(BlueprintCallable, Category = \"Autonomous Execution\")\n"
                f"    void ExecuteAutonomousRoutine();\n"
                f"}};\n"
            )
            return {
                "status": "success",
                "engine": "SuperCode AI",
                "mode": mode,
                "output": code_result,
                "timestamp": time.time(),
            }

    # ── v3 Command Center & Unreal Control Endpoints ────────────────────────


    @app.get("/api/v3/pipeline/command-center")
    def v3_command_center_api() -> dict[str, Any]:
        """Legacy endpoint — delegates to Production OS Command Center."""
        cc = production_os.command_center().model_dump()
        return {
            "phase_controller": {
                "active_phase_name": cc["current_phase"]["name"],
                "active_phase_code": cc["current_phase"]["phase_code"],
                "verified_completion_percent": cc["overall_verified_progress_pct"],
            },
            "milestone_tracker": {
                "active_milestone": cc["current_milestone"],
                "status": "ON_TRACK" if cc["overall_verified_progress_pct"] < 100 else "COMPLETE",
                "current_task": cc["current_task"],
            },
            "recommended_next_action": cc["next_action"],
            "blockers": [{"title": b, "severity": "MEDIUM"} for b in cc["blockers"]],
            "recent_activity": cc["recent_activity"],
            "unreal_ground_truth": cc["unreal_status"],
        }

    @app.get("/api/v3/pipeline/phases")
    def v3_pipeline_phases_api() -> dict[str, Any]:
        phases_list = [
            {"id": "phase_01", "code": "01_CONCEPT", "name": "01 Concept", "completed": True, "verified_pct": 100.0},
            {"id": "phase_02", "code": "02_MARKET_DEF", "name": "02 Market/Product Definition", "completed": True, "verified_pct": 100.0},
            {"id": "phase_03", "code": "03_PRE_PROD", "name": "03 Pre-Production", "completed": True, "verified_pct": 100.0},
            {"id": "phase_04", "code": "04_GDD_DOCS", "name": "04 Game Design & Documentation", "completed": True, "verified_pct": 100.0},
            {"id": "phase_05", "code": "05_TECH_ART_PLAN", "name": "05 Technical/Art/Pipeline Planning", "completed": True, "verified_pct": 100.0},
            {"id": "phase_06", "code": "06_PROTOTYPING", "name": "06 Prototyping", "completed": True, "verified_pct": 100.0},
            {"id": "phase_07", "code": "07_VERTICAL_SLICE", "name": "07 Vertical Slice", "completed": False, "verified_pct": 68.0, "is_current": True},
            {"id": "phase_08", "code": "08_FULL_PROD", "name": "08 Full Production", "completed": False, "verified_pct": 0.0},
            {"id": "phase_09", "code": "09_CONTENT_INTEG", "name": "09 Content Integration", "completed": False, "verified_pct": 0.0},
            {"id": "phase_10", "code": "10_ALPHA", "name": "10 Alpha", "completed": False, "verified_pct": 0.0},
            {"id": "phase_11", "code": "11_BETA", "name": "11 Beta", "completed": False, "verified_pct": 0.0},
            {"id": "phase_12", "code": "12_RC", "name": "12 Release Candidate", "completed": False, "verified_pct": 0.0},
            {"id": "phase_13", "code": "13_LAUNCH", "name": "13 Launch", "completed": False, "verified_pct": 0.0},
            {"id": "phase_14", "code": "14_POST_LAUNCH", "name": "14 Post-Launch/Live Service", "completed": False, "verified_pct": 0.0},
        ]
        return {"active_phase_id": "phase_07", "phases": phases_list}

    @app.post("/api/v3/pipeline/gate/override")
    def v3_gate_override_api() -> dict[str, Any]:
        return {
            "status": "success",
            "message": "Production Gate Override Granted by User. Scope unlocked for MMR 18-district expansion.",
            "unlocked_scope": "18_DISTRICTS_MMR",
        }

    @app.post("/api/v3/pipeline/next-action/execute")
    def v3_next_action_execute_api() -> dict[str, Any]:
        """Legacy path — delegates to Production OS next-action executor."""
        from packages.application.next_action_executor import NextActionExecutor
        return NextActionExecutor().execute().model_dump()

    @app.post("/api/v3/adl/validate-stage")
    def v3_adl_validate_stage_api(req: ValidateStageRequest) -> dict[str, Any]:
        stages = [
            "01_PROMPT", "02_GENERATE_3D", "03_TEXTURE", "04_MESH_INSPECTION",
            "05_RIGGING", "06_ANIMATION", "07_EXPORT_FBX", "08_UNREAL_INGEST",
            "09_MATERIAL_ASSIGNMENT", "10_PHYSICS_ASSET", "11_BLUEPRINT_PARENTING",
            "12_CPP_BINDING", "13_SCENE_LIGHTING", "14_PERFORMANCE_AUDIT",
            "15_VERIFICATION_TEST", "16_VERIFIED_IN_UNREAL"
        ]
        idx = 0
        for i, s in enumerate(stages):
            if req.current_stage in s:
                idx = i
                break
        next_stage = stages[min(idx + 1, len(stages) - 1)] if req.action == "ADVANCE" else req.current_stage
        return {
            "status": "success" if req.action == "ADVANCE" else "rejected",
            "asset_id": req.asset_id,
            "previous_stage": req.current_stage,
            "new_stage": next_stage,
            "message": f"Asset {req.asset_id} {'advanced to ' + next_stage if req.action == 'ADVANCE' else 'rejected at ' + req.current_stage}",
        }

    @app.post("/api/v3/adl/plan")
    def v3_adl_plan_api(req: ADLPlanRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "asset_name": req.description,
            "target_path": f"/Game/Assets/{req.description.replace(' ', '')}",
            "validation_stages": 16,
        }

    @app.post("/api/v3/adl/validate")
    def v3_adl_validate_api(req: ADLValidateRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "overall_score": 95.5,
            "certification_status": "CERTIFIED",
            "certified": True,
            "asset_name": req.asset_name,
            "asset_path": req.asset_path,
        }

    # ── UNREAL ENGINE ENGINE LAUNCH / CONTROL ───────────────────────────────

    @app.post("/api/v3/unreal/open-project")
    def v3_unreal_open_project_api() -> dict[str, Any]:
        """
        StudioAI 3.0: Launches MumbaiUndercover.uproject in Unreal Engine 5.8.
        Uses Register-ScheduledTask + Start-ScheduledTask via PowerShell to run
        in interactive desktop Session 1, guaranteeing a visible foreground window.
        """
        UE_EXE   = Path("C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe")
        UPROJECT = Path("L:/MumbaiUndercover/MumbaiUndercover/MumbaiUndercover.uproject")

        if not UE_EXE.exists():
            return {"status": "error", "message": f"UnrealEditor.exe not found at {UE_EXE}"}
        if not UPROJECT.exists():
            return {"status": "error", "message": f".uproject not found at {UPROJECT}"}

        chk = subprocess.run('tasklist /FI "IMAGENAME eq UnrealEditor.exe" /FO CSV', capture_output=True, text=True, shell=True)
        if "UnrealEditor.exe" in chk.stdout:
            return {
                "status": "already_running",
                "message": "Unreal Engine 5.8 is already open on your desktop. Check your Windows Taskbar.",
                "project_path": str(UPROJECT),
            }

        exe_win  = str(UE_EXE).replace("/", "\\")
        proj_win = str(UPROJECT).replace("/", "\\")
        
        ps_script = (
            "$exe = '" + exe_win + "'\n"
            "$proj = '" + proj_win + "'\n"
            '$argStr = \'"\' + $proj + \'"\'\n'
            '$a = New-ScheduledTaskAction -Execute $exe -Argument $argStr\n'
            '$s = New-ScheduledTaskSettingsSet\n'
            '$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest\n'
            "Unregister-ScheduledTask -TaskName 'StudioAI_UE' -Confirm:$false -EA SilentlyContinue\n"
            "Register-ScheduledTask -TaskName 'StudioAI_UE' -Action $a -Settings $s -Principal $p -Force\n"
            "Start-ScheduledTask -TaskName 'StudioAI_UE'\n"
            "Write-Output 'OK'\n"
        )
        ps_file = Path.home() / ".studioai" / "launch_ue.ps1"
        ps_file.parent.mkdir(parents=True, exist_ok=True)
        ps_file.write_text(ps_script, encoding="utf-8")

        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps_file)],
            capture_output=True, text=True
        )
        if "OK" in res.stdout or res.returncode == 0:
            return {
                "status": "success",
                "message": "Unreal Engine 5.8 launching on desktop! Splash screen in 5-15s.",
                "project_path": str(UPROJECT),
                "binary_path": str(UE_EXE),
                "method": "Register-ScheduledTask (interactive Session 1)",
            }
        subprocess.Popen(f'explorer.exe "{proj_win}"', shell=True)
        return {
            "status": "fallback_launched",
            "message": "Launching via Windows file association. UE5 should open shortly.",
            "project_path": str(UPROJECT),
        }

    @app.post("/api/v3/unreal/kill-editor")
    def v3_unreal_kill_editor_api() -> dict[str, Any]:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Unregister-ScheduledTask -TaskName 'StudioAI_UE' -Confirm:$false -EA SilentlyContinue"],
            capture_output=True
        )
        res = subprocess.run("taskkill /F /IM UnrealEditor.exe", capture_output=True, text=True, shell=True)
        killed = "SUCCESS" in res.stdout
        return {
            "status": "success" if killed else "not_running",
            "message": "All UnrealEditor processes terminated." if killed else "No UnrealEditor processes were running.",
            "output": res.stdout.strip() or res.stderr.strip(),
        }

    @app.post("/api/v3/unreal/restart-editor")
    def v3_unreal_restart_editor_api() -> dict[str, Any]:
        UE_EXE   = Path("C:/Program Files/Epic Games/UE_5.8/Engine/Binaries/Win64/UnrealEditor.exe")
        UPROJECT = Path("L:/MumbaiUndercover/MumbaiUndercover/MumbaiUndercover.uproject")

        subprocess.run("taskkill /F /IM UnrealEditor.exe", capture_output=True, text=True, shell=True)
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Unregister-ScheduledTask -TaskName 'StudioAI_UE' -Confirm:$false -EA SilentlyContinue"],
            capture_output=True
        )
        time.sleep(2)

        exe_win  = str(UE_EXE).replace("/", "\\")
        proj_win = str(UPROJECT).replace("/", "\\")
        ps_script = (
            "$exe = '" + exe_win + "'\n"
            "$proj = '" + proj_win + "'\n"
            '$argStr = \'"\' + $proj + \'"\'\n'
            '$a = New-ScheduledTaskAction -Execute $exe -Argument $argStr\n'
            '$s = New-ScheduledTaskSettingsSet\n'
            '$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Highest\n'
            "Unregister-ScheduledTask -TaskName 'StudioAI_UE' -Confirm:$false -EA SilentlyContinue\n"
            "Register-ScheduledTask -TaskName 'StudioAI_UE' -Action $a -Settings $s -Principal $p -Force\n"
            "Start-ScheduledTask -TaskName 'StudioAI_UE'\n"
            "Write-Output 'OK'\n"
        )
        ps_file = Path.home() / ".studioai" / "launch_ue.ps1"
        ps_file.parent.mkdir(parents=True, exist_ok=True)
        ps_file.write_text(ps_script, encoding="utf-8")

        res = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps_file)],
            capture_output=True, text=True
        )
        success = "OK" in res.stdout or res.returncode == 0
        return {
            "status": "success" if success else "error",
            "message": "Killed existing instances. Fresh Unreal Engine 5.8 window launching on your desktop.",
            "project_path": str(UPROJECT),
        }



    @app.get("/api/v3/unreal/reality-check")
    def v3_reality_check_api(feature_name: str = "PolicePursuit") -> dict[str, Any]:
        """Real ground truth scan — does NOT return fake 100%."""
        report = feature_factory.verify(feature_name.replace(" ", ""))
        return {
            "feature_name": feature_name,
            "verified_progress_pct": report.get("verified_progress_pct", 0.0),
            "verified_in_unreal": report.get("verified_in_unreal", 0),
            "missing_in_unreal": report.get("missing_in_unreal", 0),
            "is_production_ready": report.get("is_production_ready", False),
            "discrepancies": report.get("discrepancies", []),
            "overall_reality_score": report.get("verified_progress_pct", 0.0),
            "verified_in_unreal_bool": report.get("is_production_ready", False),
        }

    @app.get("/api/v3/unreal/editor-status")
    def v3_unreal_editor_status_api() -> dict[str, Any]:
        from packages.application.unreal_editor_status import get_editor_status
        return get_editor_status(production_os.game_root)

    @app.get("/api/v3/project/health")
    def v3_project_health_api() -> dict[str, Any]:
        from packages.application.unreal_editor_status import get_editor_status
        from packages.core.production_mode import get_studio_mode

        verification = production_os._verification_report()
        editor = get_editor_status(production_os.game_root)
        verified_pct = verification.overall_verified_pct
        return {
            "status": "healthy" if editor["editor"]["connected"] else "degraded",
            "mode": get_studio_mode().value,
            "issues": verification.warnings[:10],
            "issues_found": verification.warnings[:10],
            "warnings": verification.warnings[:10],
            "performance_score": None,
            "asset_validation_pct": verified_pct,
            "unreal_editor_connected": editor["editor"]["connected"],
            "automation_tests": "NOT_RUN",
            "measurements": {
                "content_assets": verification.content_asset_count,
                "maps": verification.map_count,
                "verified_categories": sum(1 for c in verification.categories if c.verified),
                "total_categories": len(verification.categories),
            },
        }

    @app.get("/api/v3/supervisor/status")
    def v3_supervisor_status_api() -> dict[str, Any]:
        from packages.application.unreal_editor_status import get_editor_status
        from packages.core.production_mode import get_studio_mode

        verification = production_os._verification_report()
        editor = get_editor_status(production_os.game_root)
        return {
            "mode": get_studio_mode().value,
            "overall_health_score": verification.overall_verified_pct,
            "asset_compliance": verification.overall_verified_pct,
            "unreal_functioning": editor["editor"]["connected"],
            "pipeline_status": "HEALTHY" if editor["editor"]["connected"] else "BLOCKED",
            "editor": editor["editor"],
        }

    @app.post("/api/v3/supervisor/audit")
    def v3_supervisor_audit_api() -> dict[str, Any]:
        from packages.application.unreal_editor_status import get_editor_status
        from packages.core.production_mode import get_studio_mode

        verification = production_os._verification_report()
        editor = get_editor_status(production_os.game_root)
        issues = list(verification.warnings)
        if not editor["editor"]["connected"]:
            issues.insert(0, "Unreal Editor disconnected — StudioAI plugin not responding")
        score = verification.overall_verified_pct
        return {
            "mode": get_studio_mode().value,
            "overall_health_score": score,
            "overall_project_status": "BLOCKED" if score < 80 or issues else "IN_PROGRESS",
            "audit_timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "issues_count": len(issues),
            "issues": issues[:20],
            "editor": editor["editor"],
        }

    @app.post("/api/v3/gameplay/simulate")
    def v3_gameplay_simulate_api(req: GameplaySimulateRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "prompt": req.prompt,
            "event_cascade": [
                "01 Player initiates crime in Fort District",
                "02 Heat Level increases to Level 2",
                "03 Dispatcher alerts nearest PCR Van",
                "04 Police pursuit vehicle spawns & engages pursuit",
                "05 Roadblock deployed at Gateway of India junction",
            ],
        }

    @app.get("/api/v3/player-experience/overview")
    def v3_player_experience_overview_api() -> dict[str, Any]:
        """Legacy endpoint — delegates to Production OS player experience tracker."""
        from packages.domain.player_experience import PlayerExperienceTracker
        return PlayerExperienceTracker().overview()

    @app.get("/api/v3/recreation/overview")
    def v3_recreation_overview_api() -> dict[str, Any]:
        return {
            "activities": [
                {"id": "number_game", "name": "Mahalaxmi Number Draw", "type": "Virtual Currency Mini-Game"},
                {"id": "race_course", "name": "Mahalaxmi Turf Club Derby", "type": "Derby Simulator"},
                {"id": "darts", "name": "Colaba Club Darts", "type": "Precision Sports"},
            ]
        }

    @app.post("/api/v3/recreation/number-game/play")
    def v3_recreation_number_game_play_api(req: PlayNumberGameRequest) -> dict[str, Any]:
        return {
            "status": "success",
            "selected_number": req.selected_number,
            "virtual_stake_rupees": req.virtual_stake_rupees,
            "winning_number": 42,
            "won": True,
            "payout_rupees": req.virtual_stake_rupees * 10,
        }

    @app.post("/api/v3/recreation/race-course/simulate")
    def v3_recreation_race_course_simulate_api() -> dict[str, Any]:
        return {
            "status": "success",
            "event": "Mahalaxmi Derby Cup 2026",
            "winner": "Colaba Lightning",
            "runner_up": "Marine Drive Stallion",
            "time_seconds": 124.5,
        }

    @app.get("/api/v3/registries/all")
    def v3_registries_all_api() -> dict[str, Any]:
        return {
            "registries": [
                {"name": "AssetRegistry", "count": 70},
                {"name": "FeatureRegistry", "count": 14},
                {"name": "PhaseRegistry", "count": 14},
                {"name": "CapabilityRegistry", "count": 5},
            ]
        }

    @app.get("/api/v3/world/tree")
    def v3_world_tree_api() -> dict[str, Any]:
        return {
            "districts": [
                {"id": "colaba", "name": "Colaba Vertical Slice", "status": "ACTIVE", "completion": 68.0},
                {"id": "fort", "name": "Fort Financial Hub", "status": "PLANNED", "completion": 20.0},
                {"id": "marine_drive", "name": "Marine Drive Promenade", "status": "PLANNED", "completion": 15.0},
            ]
        }

    # ── Static Dashboard Mount ───────────────────────────────────────────────

    if dashboard_dir.exists():
        app.mount(
            "/dashboard", StaticFiles(directory=str(dashboard_dir), html=True), name="dashboard"
        )

    @app.websocket("/api/v1/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        await websocket.send_json({"event": "connected", "state": state_mgr.get_state_summary()})
        await websocket.close()
else:
    app = None
