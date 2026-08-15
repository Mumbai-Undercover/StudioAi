"""
Asset Production Engine — orchestrates the full Unreal content pipeline.

Pipeline:
  PLAN → MANIFEST → GENERATE SOURCE → VALIDATE → IMPORT → CREATE UASSETS
  → WIRE → BUILD → TEST → VERIFY → PRODUCTION READY
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from loguru import logger
from pydantic import BaseModel, Field

from packages.application.unreal_ground_truth import GroundTruthReport, UnrealGroundTruthScanner
from packages.application.activity_log import ActivityLog, ActivityType
from packages.application.backup_manager import BackupManager
from packages.domain.asset_manifest import (
    AssetAvailability,
    FeatureManifest,
    ManifestAsset,
    ManifestBuilder,
    OutputCategory,
)
from packages.domain.asset_state import AssetStage, advance_stage, stage_progress
from packages.core.production_mode import is_production_mode
from packages.integrations.adapters import get_adapter
from packages.integrations.adapters.base import AdapterAction
from packages.integrations.unreal.bridge import UnrealAutomationBridge


class QueueItem(BaseModel):
    """Single entry in the Asset Creation Queue."""

    asset_id: str
    asset_name: str
    asset_type: str
    feature_name: str
    provider: str
    pipeline_stage: str
    progress_pct: float = 0.0
    unreal_status: str = "PENDING"
    qa_status: str = "PENDING"
    error: str = ""
    content_path: str = ""
    can_retry: bool = False


class ProductionResult(BaseModel):
    feature_name: str
    status: str
    manifest_summary: dict[str, Any] = Field(default_factory=dict)
    ground_truth: dict[str, Any] | None = None
    queue: list[QueueItem] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AssetProductionEngine:
    """
    Core orchestrator for verified Unreal content production.

    Does NOT consider C++ scaffolding or folder creation as completion.
    """

    REGISTRY_PATH = Path(".studioai/asset_registry.json")
    MANIFEST_DIR = Path(".studioai/manifests")

    def __init__(self, game_root: Path | str | None = None) -> None:
        self.game_root = Path(game_root) if game_root else Path(r"L:\MumbaiUndercover\MumbaiUndercover")
        self.ground_truth = UnrealGroundTruthScanner(self.game_root)
        self.unreal_bridge = UnrealAutomationBridge(self.game_root)
        self.MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
        self._queue: list[QueueItem] = []
        self.activity = ActivityLog()
        self.backup = BackupManager()

    def create_manifest(self, feature_name: str, category: str = "gameplay") -> FeatureManifest:
        """Step 1: Calculate every required asset before generation."""
        manifest = ManifestBuilder.build_feature_manifest(feature_name, category)
        self._save_manifest(manifest)
        logger.info(f"Manifest created for '{feature_name}': {manifest.total_count} assets required")
        return manifest

    def analyze_feature(self, feature_name: str, category: str = "gameplay") -> dict[str, Any]:
        """Analyze a feature and return required asset breakdown."""
        manifest = self.create_manifest(feature_name, category)
        gt = self.ground_truth.scan_manifest(manifest)
        return {
            "feature_name": feature_name,
            "manifest": manifest.summary(),
            "ground_truth": gt.model_dump(),
            "dependency_graph": manifest.dependency_graph(),
            "missing_assets": [a.name for a in manifest.get_missing()],
        }

    def generate_missing_assets(self, manifest: FeatureManifest) -> ProductionResult:
        """Generate all missing assets sequentially, stopping on failure."""
        self.backup.create_checkpoint(f"generate_{manifest.feature_name.replace(' ', '_')}")
        self.activity.log(
            f"Starting generation for {manifest.feature_name}",
            ActivityType.GENERATING,
            feature_name=manifest.feature_name,
        )
        errors: list[str] = []
        self._queue.clear()

        missing = self._sort_for_production(manifest.get_missing())
        if not missing:
            gt = self.ground_truth.scan_manifest(manifest)
            return ProductionResult(
                feature_name=manifest.feature_name,
                status="ALREADY_COMPLETE" if gt.is_production_ready else "NO_MISSING",
                manifest_summary=manifest.summary(),
                ground_truth=gt.model_dump(),
                queue=self._queue,
            )

        for asset in missing:
            item = self._process_asset(asset, manifest.feature_name)
            self._queue.append(item)
            if item.error:
                errors.append(f"{asset.name}: {item.error}")
                self.activity.log_failure(asset.name, item.error, "Retry generation or fix source asset")
                logger.error(f"Asset production failed: {asset.name} — {item.error}")
                if item.unreal_status in ("BLOCKED", "PENDING"):
                    # DCC tool offline or stub pending — continue so Unreal-native assets still queue
                    continue
                # Hard failure (unexpected exception, etc.) — stop the run
                break
            else:
                self.activity.log(
                    f"Processed {asset.name} → {item.pipeline_stage}",
                    ActivityType.PROCESSING,
                    asset_name=asset.name,
                    feature_name=manifest.feature_name,
                )

        self._save_manifest(manifest)
        gt = self.ground_truth.scan_manifest(manifest)
        queued = sum(
            1 for q in self._queue
            if q.unreal_status in ("QUEUED", "IN_PRODUCTION") and not q.error
        )
        blocked = sum(1 for q in self._queue if q.unreal_status == "BLOCKED")

        if queued:
            status = "IN_PROGRESS"
        elif errors and blocked and not queued:
            status = "BLOCKED"
        elif errors:
            status = "FAILED"
        else:
            status = "IN_PROGRESS"

        return ProductionResult(
            feature_name=manifest.feature_name,
            status=status,
            manifest_summary=manifest.summary(),
            ground_truth=gt.model_dump(),
            queue=self._queue,
            errors=errors,
        )

    def _process_asset(self, asset: ManifestAsset, feature_name: str) -> QueueItem:
        """Process a single asset through the pipeline."""
        item = QueueItem(
            asset_id=asset.id,
            asset_name=asset.name,
            asset_type=asset.asset_type.value,
            feature_name=feature_name,
            provider=asset.provider or "unreal",
            pipeline_stage=asset.stage.value,
            content_path=asset.content_path,
        )

        try:
            asset.availability = AssetAvailability.GENERATING
            provider = asset.provider or self._default_provider(asset)
            item.provider = provider

            if self._uses_external_source(asset):
                adapter = get_adapter(provider)
                result = self._generate_source(asset, adapter)
            else:
                adapter = get_adapter("unreal")
                result = self._create_unreal_asset(asset, adapter)

            if result.success:
                asset.stage = advance_stage(asset.stage)
                verified = self._verify_unreal_asset(asset)
                if asset.output_category == OutputCategory.UNREAL:
                    if verified:
                        asset.availability = AssetAvailability.INTEGRATED
                        item.unreal_status = "VERIFIED"
                    elif result.metadata.get("queued"):
                        asset.availability = AssetAvailability.IN_PRODUCTION
                        item.unreal_status = "QUEUED"
                    else:
                        asset.availability = AssetAvailability.IN_PRODUCTION
                        item.unreal_status = "IN_PRODUCTION"
                elif asset.source_path and self._source_is_real(asset.source_path):
                    asset.availability = AssetAvailability.IMPORTED
                    item.unreal_status = "STAGED"
                elif result.metadata.get("simulated") or result.metadata.get("fallback"):
                    # Alpha3D/Cascadeur returned a stub (API error or not wired).
                    # Do NOT hard-fail — mark as PENDING so later assets can still be queued.
                    asset.availability = AssetAvailability.AVAILABLE
                    item.unreal_status = "PENDING"
                    if result.error:
                        item.error = result.error
                else:
                    asset.availability = AssetAvailability.AVAILABLE
                    item.unreal_status = "STAGED"
                item.pipeline_stage = asset.stage.value
                item.progress_pct = round(stage_progress(asset.stage) * 100, 1)
                if not item.unreal_status or item.unreal_status == "PENDING":
                    item.unreal_status = "CREATED" if verified else "QUEUED"
            elif result.metadata.get("queued"):
                asset.availability = AssetAvailability.IN_PRODUCTION
                item.unreal_status = "QUEUED"
                item.pipeline_stage = asset.stage.value
                item.progress_pct = round(stage_progress(asset.stage) * 100, 1)
            elif result.metadata.get("pending"):
                # Stub import — waiting for real file to be placed in staging.
                # Keep the pipeline moving; do NOT stop on this asset.
                asset.availability = AssetAvailability.AVAILABLE
                item.unreal_status = "PENDING"
                item.error = result.error or ""
                item.can_retry = True
                item.pipeline_stage = asset.stage.value
            elif result.metadata.get("blocked"):
                # DCC tool offline — log but continue so Unreal-native assets still queue.
                asset.availability = AssetAvailability.MISSING
                asset.error = result.error or result.message
                item.error = asset.error
                item.unreal_status = "BLOCKED"
                item.can_retry = True
                item.pipeline_stage = asset.stage.value
            else:
                asset.stage = AssetStage.FAILED
                asset.availability = AssetAvailability.FAILED
                asset.error = result.error or result.message
                item.error = asset.error
                item.can_retry = True
                item.pipeline_stage = AssetStage.FAILED.value

        except Exception as exc:
            asset.stage = AssetStage.FAILED
            asset.availability = AssetAvailability.FAILED
            asset.error = str(exc)
            item.error = str(exc)
            item.can_retry = True

        return item

    @staticmethod
    def _source_is_real(source_path: str) -> bool:
        path = Path(source_path)
        if not path.exists() or path.stat().st_size < 64:
            return False
        if path.suffix.lower() in (".glb", ".gltf", ".fbx", ".obj", ".png", ".wav", ".exr"):
            return True
        # Reject obvious text stubs
        try:
            head = path.read_bytes()[:32]
            return not head.startswith(b"#") and not head.startswith(b"//")
        except OSError:
            return False

    def _verify_unreal_asset(self, asset: ManifestAsset) -> bool:
        if not asset.content_path:
            return False
        detail = self.ground_truth.verify_asset(asset)
        if detail.get("unreal_verified"):
            asset.unreal_verified = True
            asset.availability = AssetAvailability.VERIFIED
            return True
        return False

    def _generate_source(self, asset: ManifestAsset, adapter: Any) -> Any:
        """Generate source/production files via DCC adapter."""
        spec: dict[str, Any] = {"prompt": asset.name, "asset_type": asset.asset_type.value}

        # Pass the upstream mesh path so Blender/ZBrush adapters have an input_path.
        # Walk the staging directories for any mesh produced for this feature.
        if not spec.get("input_path"):
            feature_prefix = asset.name.split("_")[1] if "_" in asset.name else asset.name
            for staging_dir in (
                Path(".studioai/staging/alpha3d"),
                Path(".studioai/staging/blender"),
            ):
                for ext in (".glb", ".fbx", ".obj"):
                    candidate = staging_dir / f"SK_{feature_prefix}{ext}"
                    if candidate.exists() and candidate.stat().st_size >= 64:
                        spec["input_path"] = str(candidate)
                        break
                if spec.get("input_path"):
                    break
            # Also check the asset's own source_path if already set upstream
            if not spec.get("input_path") and asset.source_path:
                src = Path(asset.source_path)
                if src.exists() and src.stat().st_size >= 64:
                    spec["input_path"] = str(src)

        create_result = adapter.create(asset.name, spec)
        if not create_result.success:
            return create_result

        if create_result.output_path:
            asset.source_path = create_result.output_path

        validate_result = adapter.validate(create_result.output_path or asset.source_path)
        if validate_result.success:
            asset.stage = AssetStage.VALIDATED

        # If this is a mesh, queue Unreal import
        if asset.asset_type.value in ("FBX", "OBJ", "GLB", "GLTF", "PNG", "WAV", "SKELETAL_MESH", "STATIC_MESH"):
            unreal = get_adapter("unreal")
            import_result = unreal.import_asset(
                create_result.output_path or asset.source_path,
                asset.content_path,
                asset.asset_type.value,
            )
            if import_result.success:
                asset.stage = AssetStage.UNREAL_IMPORTED

        return create_result

    def _create_unreal_asset(self, asset: ManifestAsset, adapter: Any) -> Any:
        """Create Unreal content via the Unreal bridge."""
        spec = {
            "asset_type": asset.asset_type.value,
            "content_path": asset.content_path,
            "parent_class": self._parent_class(asset),
        }
        result = adapter.create(asset.name, spec)
        if result.success:
            asset.stage = AssetStage.UNREAL_ASSET_CREATED
        return result

    @staticmethod
    def _sort_for_production(assets: list[ManifestAsset]) -> list[ManifestAsset]:
        """Process Unreal-native assets first so Execute queues editor work immediately."""

        def priority(asset: ManifestAsset) -> tuple[int, str]:
            provider = asset.provider or AssetProductionEngine._default_provider(asset)
            if provider == "unreal" and asset.output_category == OutputCategory.UNREAL:
                return (0, asset.name)
            if asset.output_category == OutputCategory.SOURCE:
                return (2, asset.name)
            return (1, asset.name)

        return sorted(assets, key=priority)

    @staticmethod
    def _uses_external_source(asset: ManifestAsset) -> bool:
        provider = asset.provider or AssetProductionEngine._default_provider(asset)
        if provider == "unreal":
            return False
        if asset.output_category == OutputCategory.SOURCE:
            return True
        external_types = {
            "SKELETAL_MESH", "STATIC_MESH", "ANIMATION_SEQUENCE", "SKELETON",
            "PHYSICS_ASSET", "MATERIAL", "PNG", "WAV", "SOUND_WAVE",
            "FBX", "OBJ", "GLB", "GLTF", "CPP_CLASS",
        }
        return asset.asset_type.value in external_types

    @staticmethod
    def _default_provider(asset: ManifestAsset) -> str:
        type_providers = {
            "SKELETAL_MESH": "alpha3d",
            "STATIC_MESH": "alpha3d",
            "ANIMATION_SEQUENCE": "cascadeur",
            "MATERIAL": "blender",
            "PNG": "alpha3d",
            "CPP_CLASS": "ludus",
        }
        return type_providers.get(asset.asset_type.value, "unreal")

    @staticmethod
    def _parent_class(asset: ManifestAsset) -> str:
        # Explicit type map takes priority — never let AI_CONTROLLER inherit Blueprint logic
        parents = {
            "AI_CONTROLLER":        "AIController",
            "ANIMATION_BLUEPRINT":  "AnimInstance",
            "DATA_ASSET":           "PrimaryDataAsset",
            "WIDGET":               "UserWidget",
            "BEHAVIOR_TREE":        "BehaviorTree",
            "BLACKBOARD":           "BlackboardData",
            "ANIMATION_SEQUENCE":   "AnimSequence",
            "SKELETON":             "Skeleton",
            "PHYSICS_ASSET":        "PhysicsAsset",
        }
        if asset.asset_type.value in parents:
            return parents[asset.asset_type.value]
        # Blueprint: derive parent from name only when the type is actually BLUEPRINT
        if asset.asset_type.value in ("BLUEPRINT", "BP"):
            if "AIController" in asset.name:
                return "AIController"
            if "Character" in asset.name or "PlayerChar" in asset.name:
                return "Character"
            if "GameMode" in asset.name:
                return "GameModeBase"
            return "Actor"
        return "Actor"


    def get_queue(self) -> list[QueueItem]:
        return list(self._queue)

    def load_manifest(self, feature_name: str) -> FeatureManifest | None:
        path = self.MANIFEST_DIR / f"{feature_name}.json"
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return FeatureManifest(**data)

    def _save_manifest(self, manifest: FeatureManifest) -> None:
        manifest.updated_at = datetime.now(UTC)
        path = self.MANIFEST_DIR / f"{manifest.feature_name}.json"
        path.write_text(manifest.model_dump_json(indent=2), encoding="utf-8")

    def build_feature(
        self,
        feature_name: str,
        category: str = "gameplay",
        generate_missing: bool = True,
    ) -> ProductionResult:
        """
        Full verified feature build pipeline:
        ANALYZE → MANIFEST → GENERATE → GROUND TRUTH → REPORT
        """
        manifest = self.create_manifest(feature_name, category)

        if generate_missing:
            result = self.generate_missing_assets(manifest)
        else:
            gt = self.ground_truth.scan_manifest(manifest)
            result = ProductionResult(
                feature_name=feature_name,
                status="ANALYZED",
                manifest_summary=manifest.summary(),
                ground_truth=gt.model_dump(),
            )

        return result
