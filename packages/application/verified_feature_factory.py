"""
Verified Feature Factory — upgraded from code/folder generation to
complete Unreal-ready feature production.

Old: Generate code and folders
New: Generate Verified Unreal Feature (manifest → assets → import → test → verify)
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from loguru import logger
from pydantic import BaseModel, Field

from packages.application.asset_production_engine import AssetProductionEngine, ProductionResult
from packages.domain.asset_manifest import FeatureManifest, ManifestBuilder
from packages.domain.vertical_slice import VerticalSlicePlan


class FeatureAnalysis(BaseModel):
    feature_name: str
    category: str
    required_assets: int = 0
    required_cpp_classes: int = 0
    required_blueprints: int = 0
    required_data_assets: int = 0
    required_animations: int = 0
    required_audio: int = 0
    required_ui: int = 0
    required_maps: int = 0
    missing_count: int = 0
    verified_count: int = 0
    progress_pct: float = 0.0
    is_production_ready: bool = False
    dependency_graph: dict[str, list[str]] = Field(default_factory=dict)


class VerifiedFeatureFactory:
    """
    AAA Game Feature Factory v2 — produces verified Unreal-ready features.

    Pipeline buttons:
      [ ANALYZE ] [ CREATE MANIFEST ] [ GENERATE MISSING ASSETS ]
      [ BUILD FEATURE ] [ IMPORT TO UNREAL ] [ TEST IN UNREAL ]
      [ VERIFY ] [ MARK PRODUCTION READY ]
    """

    def __init__(self, game_root: Path | str | None = None) -> None:
        self.engine = AssetProductionEngine(game_root)
        self.game_root = Path(game_root) if game_root else Path(r"L:\MumbaiUndercover\MumbaiUndercover")

    def analyze(self, feature_name: str, category: str = "gameplay") -> FeatureAnalysis:
        """Analyze required assets for a feature without generating."""
        manifest = ManifestBuilder.build_feature_manifest(feature_name, category)
        gt = self.engine.ground_truth.scan_manifest(manifest)

        from packages.domain.asset_manifest import AssetType

        return FeatureAnalysis(
            feature_name=manifest.feature_name,
            category=category,
            required_assets=manifest.total_count,
            required_cpp_classes=len(manifest.get_by_type(AssetType.CPP_CLASS)),
            required_blueprints=len(manifest.get_by_type(AssetType.BLUEPRINT)),
            required_data_assets=len(manifest.get_by_type(AssetType.DATA_ASSET)),
            required_animations=len(manifest.get_by_type(AssetType.ANIMATION_SEQUENCE)),
            required_audio=len(manifest.get_by_type(AssetType.SOUND_WAVE)),
            required_ui=len(manifest.get_by_type(AssetType.WIDGET)),
            required_maps=len(manifest.get_by_type(AssetType.LEVEL)),
            missing_count=gt.missing_in_unreal,
            verified_count=gt.verified_in_unreal,
            progress_pct=gt.verified_progress_pct,
            is_production_ready=gt.is_production_ready,
            dependency_graph=manifest.dependency_graph(),
        )

    def create_manifest(self, feature_name: str, category: str = "gameplay") -> FeatureManifest:
        return self.engine.create_manifest(feature_name, category)

    def generate_missing(self, feature_name: str) -> ProductionResult:
        manifest = self.engine.load_manifest(feature_name)
        if manifest is None:
            manifest = self.engine.create_manifest(feature_name)
        return self.engine.generate_missing_assets(manifest)

    def build_feature(self, feature_name: str, category: str = "gameplay") -> ProductionResult:
        """Full build: manifest → generate → verify."""
        logger.info(f"VerifiedFeatureFactory: building '{feature_name}'")
        return self.engine.build_feature(feature_name, category, generate_missing=True)

    def verify(self, feature_name: str) -> dict[str, Any]:
        """Ground truth verification against Unreal project."""
        manifest = self.engine.load_manifest(feature_name)
        if manifest is None:
            manifest = self.engine.create_manifest(feature_name)
        report = self.engine.ground_truth.scan_manifest(manifest)
        return report.model_dump()

    def vertical_slice_plan(self) -> dict[str, Any]:
        """Return Colaba vertical slice plan with all manifests."""
        plan = VerticalSlicePlan()
        manifests = plan.build_all_manifests()
        return {
            "plan": plan.summary(),
            "dependency_tree": plan.dependency_tree(),
            "features": [
                {
                    "name": m.feature_name,
                    "assets_required": m.total_count,
                    "progress_pct": m.progress_pct,
                }
                for m in manifests
            ],
        }

    def vertical_slice_status(self) -> dict[str, Any]:
        """Scan all vertical slice features against Unreal ground truth."""
        plan = VerticalSlicePlan()
        results: list[dict[str, Any]] = []
        total_assets = 0
        total_verified = 0

        for feat in plan.features:
            manifest = ManifestBuilder.build_feature_manifest(feat.name, feat.category)
            gt = self.engine.ground_truth.scan_manifest(manifest)
            total_assets += gt.total_assets
            total_verified += gt.verified_in_unreal
            results.append({
                "feature": feat.name,
                "required": gt.total_assets,
                "verified": gt.verified_in_unreal,
                "missing": gt.missing_in_unreal,
                "progress_pct": gt.verified_progress_pct,
                "production_ready": gt.is_production_ready,
            })

        return {
            "slice_name": plan.name,
            "total_assets": total_assets,
            "total_verified": total_verified,
            "overall_progress_pct": round(total_verified / total_assets * 100, 1) if total_assets else 0.0,
            "features": results,
        }
