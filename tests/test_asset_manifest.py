"""Tests for the Asset Manifest System."""

import pytest

from packages.domain.asset_manifest import (
    AssetAvailability,
    AssetType,
    ManifestBuilder,
    OutputCategory,
)
from packages.domain.asset_state import AssetStage, advance_stage, stage_progress
from packages.domain.vertical_slice import VerticalSlicePlan


class TestAssetStateMachine:
    def test_stage_progress_planned(self):
        assert stage_progress(AssetStage.PLANNED) > 0

    def test_stage_progress_production_ready(self):
        assert stage_progress(AssetStage.PRODUCTION_READY) == 1.0

    def test_advance_stage(self):
        assert advance_stage(AssetStage.PLANNED) == AssetStage.CONCEPT
        assert advance_stage(AssetStage.PRODUCTION_READY) == AssetStage.PRODUCTION_READY

    def test_failed_stage_progress(self):
        assert stage_progress(AssetStage.FAILED) == 0.0


class TestManifestBuilder:
    def test_character_manifest_has_required_assets(self):
        manifest = ManifestBuilder.build_character_manifest("Police Officer")
        assert manifest.total_count >= 20
        assert manifest.feature_name == "PoliceOfficer"

        types = {a.asset_type for a in manifest.assets}
        assert AssetType.SKELETAL_MESH in types
        assert AssetType.BLUEPRINT in types
        assert AssetType.BEHAVIOR_TREE in types
        assert AssetType.ANIMATION_SEQUENCE in types
        assert AssetType.AI_CONTROLLER in types

    def test_vehicle_manifest_has_wheels(self):
        manifest = ManifestBuilder.build_vehicle_manifest("Police Vehicle")
        wheel_assets = [a for a in manifest.assets if "Wheel" in a.name]
        assert len(wheel_assets) == 4

    def test_pursuit_manifest_comprehensive(self):
        manifest = ManifestBuilder.build_pursuit_manifest("Police Pursuit")
        assert manifest.total_count >= 50
        assert manifest.feature_name == "PolicePursuit"

        types = {a.asset_type for a in manifest.assets}
        assert AssetType.SKELETAL_MESH in types
        assert AssetType.BEHAVIOR_TREE in types
        assert AssetType.WIDGET in types
        assert AssetType.DATA_TABLE in types
        assert AssetType.LEVEL in types
        assert AssetType.NIAGARA_SYSTEM in types
        assert AssetType.NAVIGATION in types
        assert AssetType.CPP_CLASS in types

        categories = {a.output_category for a in manifest.assets}
        assert OutputCategory.DESIGN in categories
        assert OutputCategory.SOURCE in categories
        assert OutputCategory.UNREAL in categories

    def test_availability_breakdown(self):
        manifest = ManifestBuilder.build_character_manifest("Officer")
        breakdown = manifest.availability_breakdown()
        assert breakdown["REQUIRED"] == manifest.total_count
        assert breakdown["VERIFIED"] == 0

    def test_gameplay_feature_manifest(self):
        manifest = ManifestBuilder.build_feature_manifest("Generic System", "gameplay")
        assert manifest.total_count >= 3
        assert manifest.get_asset(f"BP_{manifest.feature_name}") is not None

    def test_pursuit_routes_to_comprehensive_manifest(self):
        manifest = ManifestBuilder.build_feature_manifest("Police Pursuit", "gameplay")
        assert manifest.feature_name == "PolicePursuit"
        assert manifest.total_count >= 50

    def test_manifest_summary(self):
        manifest = ManifestBuilder.build_character_manifest("Test NPC")
        summary = manifest.summary()
        assert summary["total"] == manifest.total_count
        assert summary["progress_pct"] == 0.0
        assert summary["is_production_ready"] is False

    def test_dependency_graph(self):
        manifest = ManifestBuilder.build_character_manifest("Officer")
        graph = manifest.dependency_graph()
        assert isinstance(graph, dict)
        assert len(graph) == manifest.total_count

    def test_get_missing_initially_all(self):
        manifest = ManifestBuilder.build_character_manifest("Officer")
        missing = manifest.get_missing()
        assert len(missing) == manifest.total_count


class TestVerticalSlice:
    def test_slice_has_features(self):
        plan = VerticalSlicePlan()
        assert len(plan.features) >= 20

    def test_slice_builds_manifests(self):
        plan = VerticalSlicePlan()
        manifests = plan.build_all_manifests()
        assert len(manifests) == len(plan.features)

    def test_slice_summary(self):
        plan = VerticalSlicePlan()
        summary = plan.summary()
        assert summary["feature_count"] == len(plan.features)
        assert summary["total_assets"] > 0

    def test_dependency_tree(self):
        plan = VerticalSlicePlan()
        tree = plan.dependency_tree()
        assert "Police Pursuit" in tree
        assert "Police AI" in tree["Police Pursuit"]
