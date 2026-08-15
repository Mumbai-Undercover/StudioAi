"""Tests for Asset Production Engine and Verified Feature Factory."""

import pytest

from packages.application.asset_production_engine import AssetProductionEngine
from packages.application.unreal_ground_truth import UnrealGroundTruthScanner
from packages.application.verified_feature_factory import VerifiedFeatureFactory
from packages.domain.asset_manifest import ManifestBuilder


class TestGroundTruthScanner:
    def test_verify_source_asset_missing(self, tmp_path):
        scanner = UnrealGroundTruthScanner(game_root=tmp_path)
        manifest = ManifestBuilder.build_character_manifest("Test")
        report = scanner.scan_manifest(manifest)
        assert report.total_assets == manifest.total_count
        assert report.verified_in_unreal == 0
        assert report.is_production_ready is False

    def test_scan_content_tree_nonexistent(self, tmp_path):
        scanner = UnrealGroundTruthScanner(game_root=tmp_path / "nonexistent")
        result = scanner.scan_content_tree()
        assert result["exists"] is False


class TestAssetProductionEngine:
    def test_create_manifest(self, tmp_path):
        engine = AssetProductionEngine(game_root=tmp_path)
        manifest = engine.create_manifest("Police Officer", "character")
        assert manifest.total_count >= 20
        loaded = engine.load_manifest(manifest.feature_name)
        assert loaded is not None
        assert loaded.total_count == manifest.total_count

    def test_analyze_feature(self, tmp_path):
        engine = AssetProductionEngine(game_root=tmp_path)
        analysis = engine.analyze_feature("Police Vehicle", "vehicle")
        assert "manifest" in analysis
        assert "missing_assets" in analysis
        assert len(analysis["missing_assets"]) > 0

    def test_generate_missing_processes_assets(self, tmp_path):
        engine = AssetProductionEngine(game_root=tmp_path)
        manifest = engine.create_manifest("Police Pursuit")
        result = engine.generate_missing_assets(manifest)
        assert result.feature_name == "PolicePursuit"
        assert len(result.queue) > 0


class TestVerifiedFeatureFactory:
    def test_analyze(self, tmp_path):
        factory = VerifiedFeatureFactory(game_root=tmp_path)
        analysis = factory.analyze("Police Officer", "character")
        assert analysis.required_assets >= 20
        assert analysis.required_blueprints >= 1
        assert analysis.is_production_ready is False

    def test_vertical_slice_plan(self, tmp_path):
        factory = VerifiedFeatureFactory(game_root=tmp_path)
        plan = factory.vertical_slice_plan()
        assert plan["plan"]["feature_count"] >= 20
        assert plan["plan"]["total_assets"] > 0

    def test_vertical_slice_status(self, tmp_path):
        factory = VerifiedFeatureFactory(game_root=tmp_path)
        status = factory.vertical_slice_status()
        assert status["overall_progress_pct"] == 0.0
        assert len(status["features"]) >= 20

    def test_verify(self, tmp_path):
        factory = VerifiedFeatureFactory(game_root=tmp_path)
        factory.create_manifest("Police Officer")
        report = factory.verify("PoliceOfficer")
        assert report["is_production_ready"] is False
