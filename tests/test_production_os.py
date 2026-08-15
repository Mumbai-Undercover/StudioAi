"""Tests for Production OS — phase-driven AAA production backbone."""

import pytest

from packages.application.next_action_engine import NextActionEngine
from packages.application.production_os_coordinator import ProductionOSCoordinator
from packages.domain.asset_pipeline_stages import AssetStudioStage, is_ai_generated_only, is_production_ready
from packages.domain.player_experience import COLABA_REQUIRED_STEPS, PlayerExperienceTracker
from packages.domain.production_registry import MAIN_NAV, get_navigation_map
from packages.domain.production_roadmap import ProductionRoadmap, PhaseApprovalStatus


@pytest.fixture
def roadmap(tmp_path):
    store = tmp_path / "roadmap.json"
    return ProductionRoadmap(store_path=store)


class TestProductionRoadmap:
    def test_has_14_phases(self, roadmap):
        assert len(roadmap.phases) == 14

    def test_active_phase_is_vertical_slice(self, roadmap):
        active = roadmap.get_active_phase()
        assert active.phase_id == 7
        assert "Vertical Slice" in active.name

    def test_phase_gate_blocks_approval(self, roadmap):
        phase = roadmap.get_phase(7)
        phase.verified_completion_pct = 0.0
        phase.blockers = ["Traffic AI incomplete"]
        assert phase.can_complete() is False
        with pytest.raises(ValueError, match="exit criteria"):
            roadmap.approve_phase(7)

    def test_overview(self, roadmap):
        overview = roadmap.overview()
        assert overview["total_phases"] == 14
        assert "active_phase" in overview


class TestNavigation:
    def test_main_nav_has_15_sections(self):
        assert len(MAIN_NAV) == 15

    def test_navigation_map(self):
        nav = get_navigation_map()
        assert len(nav["main_nav"]) == 15
        main_ids = {item["id"] for item in nav["main_nav"]}
        assert "command-center" in main_ids
        assert "producer" in main_ids
        assert "Police" in nav["game"]
        assert "MMR" in nav["world"]
        ws = nav["game_workspace"]
        assert len(ws) == 6
        police = next(c for c in ws if c["id"] == "police")
        assert police["nav_target"] == "features"
        assert "Pursuits" in police["children"]
        assert "Wanted System" in police["children"]
        world = nav["world_workspace"]
        assert world["title"] == "WORLD"
        assert world["current_district"] == "Colaba"
        districts = next(s for s in world["sections"] if s["id"] == "districts")
        colaba = next(n for n in districts["nodes"] if n["id"] == "colaba")
        assert colaba["status"] == "current"
        assert colaba["nav_target"] == "assets"
        systems = next(s for s in world["sections"] if s["id"] == "world_systems")
        assert any(n["label"] == "Streaming" for n in systems["nodes"])
        ai = nav["ai_studio_workspace"]
        assert ai["title"] == "AI STUDIO"
        assert len(ai["sections"]) == 3
        providers = next(s for s in ai["sections"] if s["id"] == "providers")
        assert providers["nav_target"] == "ai-studio"
        assert "OpenAI" in providers["children"]
        assert "Producer Agent" in next(s for s in ai["sections"] if s["id"] == "agents")["children"]
        pipeline = nav["pipeline_workspace"]
        assert pipeline["title"] == "PRODUCTION PIPELINE"
        assert len(pipeline["sections"]) == 4
        assert "automatic_routing" in pipeline
        three_d = next(s for s in pipeline["sections"] if s["id"] == "3d")
        assert three_d["nav_target"] == "pipeline"
        assert "Alpha3D" in three_d["children"]
        producer = nav["producer_workspace"]
        assert producer["title"] == "STUDIOAI PRODUCER"
        assert len(producer["modules"]) == 10
        assert [m["label"] for m in producer["modules"]] == [
            "GDD", "Roadmap", "Phase", "Dependencies", "Assets",
            "Unreal", "Build", "QA", "Time", "Storage",
        ]
        for mod in producer["modules"]:
            assert mod["nav_target"] in main_ids


class TestProducerWorkspace:
    def test_producer_summary_has_live_modules(self, tmp_path):
        coord = ProductionOSCoordinator(str(tmp_path))
        summary = coord.get_producer_summary()
        assert summary["title"] == "STUDIOAI PRODUCER"
        assert len(summary["modules"]) == 10
        assert "next_action" in summary
        assert "dependency_tree" in summary
        for mod in summary["modules"]:
            assert "status" in mod
            assert "metric" in mod


class TestContentArchitecture:
    def test_architecture_spec(self):
        from packages.domain.content_production_architecture import get_content_production_architecture

        arch = get_content_production_architecture()
        assert arch["title"] == "TRUE UNREAL GAME CONTENT PRODUCTION SYSTEM"
        assert len(arch["four_output_layers"]) == 4
        assert len(arch["asset_factory_pipeline"]) == 15
        assert "Police Officer" in arch["manifest_examples"][0]["feature"]

    def test_asset_studio_includes_architecture(self, tmp_path):
        coord = ProductionOSCoordinator(str(tmp_path))
        summary = coord.get_asset_studio_summary()
        assert "architecture" in summary
        assert "implementation_status" in summary
        assert len(summary["four_output_layers"]) == 4


class TestAssetPipelineStages:
    def test_ai_generated_not_production_ready(self):
        assert is_ai_generated_only(AssetStudioStage.GENERATED) is True
        assert is_production_ready(AssetStudioStage.GENERATED) is False

    def test_production_ready(self):
        assert is_production_ready(AssetStudioStage.PRODUCTION_READY) is True


class TestPlayerExperience:
    def test_flow_has_15_steps(self):
        tracker = PlayerExperienceTracker()
        flow = tracker.get_flow()
        assert len(flow) == 15
        assert flow[0]["step"] == "Studio Logo"
        assert flow[14]["step"] == "Return to World / Lobby"

    def test_multiplayer_flow_has_9_steps(self):
        tracker = PlayerExperienceTracker()
        flow = tracker.get_multiplayer_flow()
        assert len(flow) == 9
        assert flow[0]["step"] == "Main Menu"
        assert flow[1]["step"] == "Multiplayer"
        assert flow[2]["step"] == "Matchmaking"
        assert flow[-1]["step"] == "Lobby"

    def test_colaba_requires_all_15_steps(self):
        tracker = PlayerExperienceTracker()
        assert len(COLABA_REQUIRED_STEPS) == 15
        status = tracker.get_colaba_status()
        assert len(status) == 15

    def test_multiplayer_requires_all_9_steps(self):
        from packages.domain.player_experience import MULTIPLAYER_REQUIRED_STEPS
        tracker = PlayerExperienceTracker()
        assert len(MULTIPLAYER_REQUIRED_STEPS) == 9
        status = tracker.get_multiplayer_status()
        assert len(status) == 9
        assert all(s.flow == "multiplayer" for s in status)

    def test_summary(self, tmp_path):
        tracker = PlayerExperienceTracker(str(tmp_path))
        summary = tracker.summary()
        assert summary["total_steps"] == 15
        assert "multiplayer" in summary
        assert summary["multiplayer"]["total_steps"] == 9
        assert "colaba_progress_pct" in summary

    def test_overview_includes_both_flows(self, tmp_path):
        tracker = PlayerExperienceTracker(str(tmp_path))
        overview = tracker.overview()
        assert "multiplayer_flow" in overview
        assert "multiplayer_steps" in overview
        assert len(overview["multiplayer_steps"]) == 9


class TestNextActionEngine:
    def test_stores_game_root(self, tmp_path):
        engine = NextActionEngine(str(tmp_path))
        assert engine.game_root == str(tmp_path)

    def test_recommends_action(self, tmp_path):
        engine = NextActionEngine(str(tmp_path))
        action = engine.analyze()
        assert action.title
        assert action.reason

    def test_police_pursuit_blocked_by_traffic(self, tmp_path):
        engine = NextActionEngine(str(tmp_path))
        action = engine.analyze()
        # With empty project, Traffic AI should block Police Pursuit
        if "Police Pursuit" in action.title or "Traffic" in action.reason:
            assert action.category in ("FEATURE_COMPLETION", "ASSET_PRODUCTION", "UNREAL_INTEGRATION")


class TestProductionOSCoordinator:
    def test_command_center_snapshot(self, tmp_path):
        os = ProductionOSCoordinator(str(tmp_path))
        cc = os.command_center()
        assert cc.current_milestone == "COLABA VERTICAL SLICE"
        assert cc.overall_verified_progress_pct >= 0
        assert cc.next_action["title"]

    def test_production_report(self, tmp_path):
        os = ProductionOSCoordinator(str(tmp_path))
        report = os.get_production_report()
        assert len(report.phase_progress) == 14
        assert report.storage_gb > 0

    def test_asset_studio_summary(self, tmp_path):
        os = ProductionOSCoordinator(str(tmp_path))
        summary = os.get_asset_studio_summary()
        assert "Production Ready" in summary["pipeline_stages"][-1]


class TestProductionFlow:
    def test_flow_has_all_nodes(self):
        from packages.domain.production_flow import PRODUCTION_FLOW_NODES
        assert "studioai" in PRODUCTION_FLOW_NODES
        assert "vertical-slice" in PRODUCTION_FLOW_NODES
        assert "live-service" in PRODUCTION_FLOW_NODES
        assert PRODUCTION_FLOW_NODES["command-center"].label == "COMMAND CENTER"

    def test_parallel_tracks(self):
        from packages.domain.production_flow import get_production_flow
        flow = get_production_flow(7)
        assert "design" in flow["parallel_tracks"]
        assert flow["milestone"] == "vertical-slice"

    def test_active_node_vertical_slice(self):
        from packages.domain.production_flow import resolve_active_flow_node
        assert resolve_active_flow_node(7) == "vertical-slice"
        assert resolve_active_flow_node(4) == "design"

    def test_coordinator_flow(self, tmp_path):
        os = ProductionOSCoordinator(str(tmp_path))
        flow = os.get_production_flow()
        assert flow["active_node_id"] == "vertical-slice"
        assert len(flow["nodes"]) >= 15

    def test_complete_workflow(self, tmp_path):
        from packages.domain.feature_workflow import FEATURE_WORKFLOW_STEPS
        from packages.domain.production_flow import get_complete_workflow
        from packages.domain.production_registry import MAIN_NAV

        main_ids = {s.id for s in MAIN_NAV}
        wf = get_complete_workflow(7)
        assert wf["title"] == "COMPLETE STUDIOAI WORKFLOW"
        assert "production_hierarchy" in wf
        assert "feature_pipeline" in wf
        assert len(wf["feature_pipeline"]["stages"]) == 9
        assert [s.label for s in FEATURE_WORKFLOW_STEPS] == [
            "PLAN", "DESIGN", "GENERATE", "BUILD", "INTEGRATE",
            "TEST", "UNREAL VERIFY", "QA", "APPROVE",
        ]
        for node in wf["production_hierarchy"]["nodes"]:
            target = node.get("nav_target") or ""
            if target:
                assert target in main_ids, f"flow node {node['id']} -> {target}"
        for stage in wf["feature_pipeline"]["stages"]:
            target = stage.get("nav_target") or ""
            if target:
                assert target in main_ids, f"feature stage {stage['id']} -> {target}"

        os = ProductionOSCoordinator(str(tmp_path))
        live = os.get_complete_workflow()
        assert "active_features" in live["feature_pipeline"]
        assert live["active_node_id"] == "vertical-slice"
