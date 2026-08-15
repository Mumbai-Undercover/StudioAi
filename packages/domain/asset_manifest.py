"""
Asset Manifest System — calculates every required asset before generation begins.

Distinguishes:
  - DESIGN OUTPUT (specs, GDD)
  - SOURCE/PRODUCTION OUTPUT (FBX, textures, WAV, C++)
  - UNREAL CONTENT OUTPUT (.uasset, Blueprints, maps)
  - VERIFIED GAMEPLAY OUTPUT (tested, production-ready)
"""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

from packages.domain.asset_state import AssetStage


class OutputCategory(StrEnum):
    """Four fundamental output types StudioAI must distinguish."""

    DESIGN = "DESIGN"
    SOURCE = "SOURCE"
    UNREAL = "UNREAL"
    VERIFIED = "VERIFIED"


class AssetType(StrEnum):
    """Unreal and source asset types."""

    # Source / production
    CPP_CLASS = "CPP_CLASS"
    JSON_DATA = "JSON_DATA"
    FBX = "FBX"
    OBJ = "OBJ"
    GLB = "GLB"
    GLTF = "GLTF"
    PNG = "PNG"
    EXR = "EXR"
    WAV = "WAV"
    ANIMATION_FILE = "ANIMATION_FILE"

    # Unreal content
    UASSET = "UASSET"
    UMAP = "UMAP"
    BLUEPRINT = "BLUEPRINT"
    MATERIAL = "MATERIAL"
    MATERIAL_INSTANCE = "MATERIAL_INSTANCE"
    STATIC_MESH = "STATIC_MESH"
    SKELETAL_MESH = "SKELETAL_MESH"
    SKELETON = "SKELETON"
    PHYSICS_ASSET = "PHYSICS_ASSET"
    ANIMATION_SEQUENCE = "ANIMATION_SEQUENCE"
    ANIMATION_BLUEPRINT = "ANIMATION_BLUEPRINT"
    DATA_ASSET = "DATA_ASSET"
    DATA_TABLE = "DATA_TABLE"
    NIAGARA_SYSTEM = "NIAGARA_SYSTEM"
    SOUND_WAVE = "SOUND_WAVE"
    WIDGET = "WIDGET"
    BEHAVIOR_TREE = "BEHAVIOR_TREE"
    BLACKBOARD = "BLACKBOARD"
    AI_CONTROLLER = "AI_CONTROLLER"
    NAVIGATION = "NAVIGATION"
    LEVEL = "LEVEL"


class AssetAvailability(StrEnum):
    """Ground-truth availability status."""

    REQUIRED = "REQUIRED"
    AVAILABLE = "AVAILABLE"
    MISSING = "MISSING"
    FAILED = "FAILED"
    IN_PRODUCTION = "IN_PRODUCTION"
    GENERATING = "GENERATING"
    PROCESSING = "PROCESSING"
    IMPORTED = "IMPORTED"
    INTEGRATED = "INTEGRATED"
    VERIFIED = "VERIFIED"


class ManifestAsset(BaseModel):
    """Single asset entry in a feature manifest."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    asset_type: AssetType
    output_category: OutputCategory
    content_path: str = ""  # e.g. /Game/Police/Characters/BP_PoliceOfficer
    source_path: str = ""  # e.g. .studioai/staging/PoliceOfficer.fbx
    provider: str = ""  # alpha3d, blender, unreal, etc.
    stage: AssetStage = AssetStage.PLANNED
    availability: AssetAvailability = AssetAvailability.REQUIRED
    dependencies: list[str] = Field(default_factory=list)  # asset ids
    required_by: list[str] = Field(default_factory=list)
    feature: str = ""
    phase: str = ""
    source_version: str = ""
    source_hash: str = ""
    pipeline_stage: str = ""
    unreal_status: str = "UNKNOWN"
    compile_status: str = "UNKNOWN"
    test_status: str = "NOT_RUN"
    qa_status: str = "PENDING"
    performance_budget: str = ""
    memory_budget: str = ""
    lod_count: int = 0
    triangle_count: int = 0
    texture_resolution: str = ""
    file_size_bytes: int = 0
    generated_at: datetime | None = None
    last_verified: datetime | None = None
    verified_by: str = ""
    failure_reason: str = ""
    retry_count: int = 0
    unreal_verified: bool = False
    error: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class FeatureManifest(BaseModel):
    """Complete asset manifest for a game feature."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    feature_name: str
    description: str = ""
    category: str = "gameplay"
    assets: list[ManifestAsset] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def total_count(self) -> int:
        return len(self.assets)

    @property
    def verified_count(self) -> int:
        return sum(1 for a in self.assets if a.availability == AssetAvailability.VERIFIED)

    @property
    def missing_count(self) -> int:
        return sum(1 for a in self.assets if a.availability == AssetAvailability.MISSING)

    @property
    def failed_count(self) -> int:
        return sum(1 for a in self.assets if a.availability == AssetAvailability.FAILED)

    @property
    def in_production_count(self) -> int:
        return sum(1 for a in self.assets if a.availability == AssetAvailability.IN_PRODUCTION)

    @property
    def progress_pct(self) -> float:
        if not self.assets:
            return 0.0
        return round(self.verified_count / self.total_count * 100, 1)

    @property
    def is_production_ready(self) -> bool:
        return self.total_count > 0 and self.verified_count == self.total_count

    def get_asset(self, name: str) -> ManifestAsset | None:
        for a in self.assets:
            if a.name == name:
                return a
        return None

    def get_missing(self) -> list[ManifestAsset]:
        return [a for a in self.assets if a.availability in (AssetAvailability.MISSING, AssetAvailability.REQUIRED)]

    def availability_breakdown(self) -> dict[str, int]:
        """Return counts by availability status for missing asset detection UI."""
        counts: dict[str, int] = {s.value: 0 for s in AssetAvailability}
        for a in self.assets:
            counts[a.availability.value] = counts.get(a.availability.value, 0) + 1
        return counts

    def get_by_type(self, asset_type: AssetType) -> list[ManifestAsset]:
        return [a for a in self.assets if a.asset_type == asset_type]

    def dependency_graph(self) -> dict[str, list[str]]:
        """Return adjacency list: asset_name -> [dependency_names]."""
        id_to_name = {a.id: a.name for a in self.assets}
        graph: dict[str, list[str]] = {}
        for a in self.assets:
            graph[a.name] = [id_to_name[dep_id] for dep_id in a.dependencies if dep_id in id_to_name]
        return graph

    def summary(self) -> dict[str, Any]:
        by_type: dict[str, int] = {}
        by_category: dict[str, int] = {}
        for a in self.assets:
            by_type[a.asset_type.value] = by_type.get(a.asset_type.value, 0) + 1
            by_category[a.output_category.value] = by_category.get(a.output_category.value, 0) + 1
        return {
            "feature_name": self.feature_name,
            "total": self.total_count,
            "verified": self.verified_count,
            "missing": self.missing_count,
            "failed": self.failed_count,
            "in_production": self.in_production_count,
            "progress_pct": self.progress_pct,
            "is_production_ready": self.is_production_ready,
            "by_type": by_type,
            "by_category": by_category,
            "availability": self.availability_breakdown(),
        }


class ManifestBuilder:
    """Builds asset manifests from feature templates."""

    @staticmethod
    def _asset(
        name: str,
        asset_type: AssetType,
        category: OutputCategory,
        content_path: str = "",
        provider: str = "",
        deps: list[str] | None = None,
    ) -> ManifestAsset:
        return ManifestAsset(
            name=name,
            asset_type=asset_type,
            output_category=category,
            content_path=content_path or f"/Game/{name}",
            provider=provider,
            dependencies=deps or [],
        )

    @classmethod
    def build_character_manifest(cls, name: str, content_root: str = "Characters") -> FeatureManifest:
        """Build manifest for a complete playable character (e.g. Police Officer)."""
        prefix = name.replace(" ", "")
        root = f"/Game/{content_root}/{prefix}"
        assets: list[ManifestAsset] = []

        # Skeletal mesh chain
        sk = cls._asset(f"SK_{prefix}", AssetType.SKELETAL_MESH, OutputCategory.UNREAL, f"{root}/SK_{prefix}", "alpha3d")
        skel = cls._asset(f"SK_{prefix}_Skeleton", AssetType.SKELETON, OutputCategory.UNREAL, f"{root}/SK_{prefix}_Skeleton", "blender")
        phys = cls._asset(f"PHYS_{prefix}", AssetType.PHYSICS_ASSET, OutputCategory.UNREAL, f"{root}/PHYS_{prefix}", "unreal", deps=[sk.id])
        assets.extend([sk, skel, phys])

        # Materials & textures
        mat = cls._asset(f"M_{prefix}", AssetType.MATERIAL, OutputCategory.UNREAL, f"{root}/M_{prefix}", "blender")
        mi = cls._asset(f"MI_{prefix}Uniform", AssetType.MATERIAL_INSTANCE, OutputCategory.UNREAL, f"{root}/MI_{prefix}Uniform", "unreal", deps=[mat.id])
        for tex_suffix in ("Face", "Body", "Uniform"):
            assets.append(cls._asset(f"T_{prefix}{tex_suffix}", AssetType.PNG, OutputCategory.SOURCE, provider="alpha3d", deps=[mat.id]))
        assets.extend([mat, mi])

        # Animations
        anim_names = ("Idle", "Walk", "Run", "Sprint", "Aim", "Shoot", "Arrest", "Death")
        anim_ids: list[str] = []
        for anim in anim_names:
            a = cls._asset(f"ANIM_{prefix}_{anim}", AssetType.ANIMATION_SEQUENCE, OutputCategory.UNREAL, f"{root}/Animations/ANIM_{prefix}_{anim}", "cascadeur", deps=[sk.id, skel.id])
            anim_ids.append(a.id)
            assets.append(a)

        # Blueprints & AI
        bp = cls._asset(f"BP_{prefix}", AssetType.BLUEPRINT, OutputCategory.UNREAL, f"{root}/BP_{prefix}", "unreal", deps=[sk.id, skel.id, phys.id] + anim_ids[:3])
        abp = cls._asset(f"ABP_{prefix}", AssetType.ANIMATION_BLUEPRINT, OutputCategory.UNREAL, f"{root}/ABP_{prefix}", "unreal", deps=[sk.id, skel.id] + anim_ids)
        aic = cls._asset(f"BP_{prefix}AIController", AssetType.AI_CONTROLLER, OutputCategory.UNREAL, f"{root}/BP_{prefix}AIController", "unreal")
        bb = cls._asset(f"BB_{prefix}", AssetType.BLACKBOARD, OutputCategory.UNREAL, f"{root}/AI/BB_{prefix}", "unreal")
        bt = cls._asset(f"BT_{prefix}", AssetType.BEHAVIOR_TREE, OutputCategory.UNREAL, f"{root}/AI/BT_{prefix}", "unreal", deps=[bb.id, aic.id])
        da = cls._asset(f"DA_{prefix}", AssetType.DATA_ASSET, OutputCategory.UNREAL, f"{root}/Data/DA_{prefix}", "unreal")
        cpp = cls._asset(f"{prefix}Character", AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus")
        assets.extend([bp, abp, aic, bb, bt, da, cpp])

        return FeatureManifest(feature_name=prefix, description=f"Complete character: {name}", category="character", assets=assets)

    @classmethod
    def build_vehicle_manifest(cls, name: str, content_root: str = "Vehicles") -> FeatureManifest:
        """Build manifest for a complete vehicle (e.g. Police Car)."""
        prefix = name.replace(" ", "")
        root = f"/Game/{content_root}/{prefix}"
        assets: list[ManifestAsset] = []

        body = cls._asset(f"SM_{prefix}", AssetType.STATIC_MESH, OutputCategory.UNREAL, f"{root}/SM_{prefix}", "alpha3d")
        assets.append(body)

        wheel_ids: list[str] = []
        for pos in ("FL", "FR", "RL", "RR"):
            w = cls._asset(f"SM_{prefix}_Wheel_{pos}", AssetType.STATIC_MESH, OutputCategory.UNREAL, f"{root}/SM_{prefix}_Wheel_{pos}", "blender", deps=[body.id])
            wheel_ids.append(w.id)
            assets.append(w)

        mat = cls._asset(f"M_{prefix}", AssetType.MATERIAL, OutputCategory.UNREAL, f"{root}/M_{prefix}", "blender")
        mi = cls._asset(f"MI_{prefix}", AssetType.MATERIAL_INSTANCE, OutputCategory.UNREAL, f"{root}/MI_{prefix}", "unreal", deps=[mat.id])
        for tex in ("Body", "Decals", "Lights"):
            assets.append(cls._asset(f"T_{prefix}_{tex}", AssetType.PNG, OutputCategory.SOURCE, provider="alpha3d"))
        assets.extend([mat, mi])

        for audio in ("Engine", "Siren", "Horn"):
            assets.append(cls._asset(f"A_{prefix}_{audio}", AssetType.SOUND_WAVE, OutputCategory.UNREAL, f"{root}/Audio/A_{prefix}_{audio}", "unreal"))

        bb = cls._asset(f"BB_{prefix}", AssetType.BLACKBOARD, OutputCategory.UNREAL, f"{root}/AI/BB_{prefix}", "unreal")
        bt = cls._asset(f"BT_{prefix}", AssetType.BEHAVIOR_TREE, OutputCategory.UNREAL, f"{root}/AI/BT_{prefix}", "unreal", deps=[bb.id])
        bp = cls._asset(f"BP_{prefix}", AssetType.BLUEPRINT, OutputCategory.UNREAL, f"{root}/BP_{prefix}", "unreal", deps=[body.id, mat.id, mi.id] + wheel_ids)
        cpp = cls._asset(f"{prefix}Vehicle", AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus")
        assets.extend([bb, bt, bp, cpp])

        return FeatureManifest(feature_name=prefix, description=f"Complete vehicle: {name}", category="vehicle", assets=assets)

    @classmethod
    def build_pursuit_manifest(cls, name: str = "Police Pursuit") -> FeatureManifest:
        """
        Comprehensive manifest for Police Pursuit feature.
        Composes characters, vehicles, AI, audio, UI, maps, navigation, VFX, and code.
        """
        prefix = "PolicePursuit"
        root = f"/Game/Police/Pursuit"
        assets: list[ManifestAsset] = []

        # Design spec
        assets.append(cls._asset(f"GDD_{prefix}", AssetType.JSON_DATA, OutputCategory.DESIGN, f"{root}/Design/GDD_{prefix}"))

        # Police characters (2 archetypes)
        for role in ("Officer", "SWAT"):
            char_root = f"/Game/Police/Characters/{role}"
            sk = cls._asset(f"SK_Police{role}", AssetType.SKELETAL_MESH, OutputCategory.UNREAL, f"{char_root}/SK_Police{role}", "alpha3d")
            skel = cls._asset(f"SK_Police{role}_Skeleton", AssetType.SKELETON, OutputCategory.UNREAL, f"{char_root}/SK_Police{role}_Skeleton", "blender", deps=[sk.id])
            phys = cls._asset(f"PHYS_Police{role}", AssetType.PHYSICS_ASSET, OutputCategory.UNREAL, f"{char_root}/PHYS_Police{role}", "unreal", deps=[sk.id])
            mat = cls._asset(f"M_Police{role}", AssetType.MATERIAL, OutputCategory.UNREAL, f"{char_root}/M_Police{role}", "blender")
            mi = cls._asset(f"MI_Police{role}Uniform", AssetType.MATERIAL_INSTANCE, OutputCategory.UNREAL, f"{char_root}/MI_Police{role}Uniform", "unreal", deps=[mat.id])
            for anim in ("Idle", "Run", "Aim", "Shoot", "Arrest"):
                assets.append(cls._asset(f"ANIM_Police{role}_{anim}", AssetType.ANIMATION_SEQUENCE, OutputCategory.UNREAL, f"{char_root}/Animations/ANIM_{anim}", "cascadeur", deps=[sk.id, skel.id]))
            abp = cls._asset(f"ABP_Police{role}", AssetType.ANIMATION_BLUEPRINT, OutputCategory.UNREAL, f"{char_root}/ABP_Police{role}", "unreal", deps=[sk.id, skel.id])
            bp = cls._asset(f"BP_Police{role}", AssetType.BLUEPRINT, OutputCategory.UNREAL, f"{char_root}/BP_Police{role}", "unreal", deps=[sk.id, skel.id, phys.id])
            aic = cls._asset(f"AIC_Police{role}", AssetType.AI_CONTROLLER, OutputCategory.UNREAL, f"{char_root}/AIC_Police{role}", "unreal")
            bb = cls._asset(f"BB_Police{role}", AssetType.BLACKBOARD, OutputCategory.UNREAL, f"{char_root}/AI/BB_Police{role}", "unreal")
            bt = cls._asset(f"BT_Police{role}", AssetType.BEHAVIOR_TREE, OutputCategory.UNREAL, f"{char_root}/AI/BT_Police{role}", "unreal", deps=[bb.id, aic.id])
            da = cls._asset(f"DA_Police{role}", AssetType.DATA_ASSET, OutputCategory.UNREAL, f"{char_root}/Data/DA_Police{role}", "unreal")
            cpp = cls._asset(f"Police{role}Character", AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus")
            assets.extend([sk, skel, phys, mat, mi, abp, bp, aic, bb, bt, da, cpp])

        # Police vehicle
        veh_root = "/Game/Police/Vehicles/PoliceCar"
        body = cls._asset("SM_PoliceCar", AssetType.STATIC_MESH, OutputCategory.UNREAL, f"{veh_root}/SM_PoliceCar", "alpha3d")
        for pos in ("FL", "FR", "RL", "RR"):
            assets.append(cls._asset(f"SM_PoliceCar_Wheel_{pos}", AssetType.STATIC_MESH, OutputCategory.UNREAL, f"{veh_root}/SM_PoliceCar_Wheel_{pos}", "blender", deps=[body.id]))
        assets.append(cls._asset("M_PoliceCar", AssetType.MATERIAL, OutputCategory.UNREAL, f"{veh_root}/M_PoliceCar", "blender"))
        assets.append(cls._asset("MI_PoliceCar", AssetType.MATERIAL_INSTANCE, OutputCategory.UNREAL, f"{veh_root}/MI_PoliceCar", "unreal"))
        for audio in ("Engine", "Siren", "Horn"):
            assets.append(cls._asset(f"A_PoliceCar_{audio}", AssetType.SOUND_WAVE, OutputCategory.UNREAL, f"{veh_root}/Audio/A_{audio}", "unreal"))
        assets.append(cls._asset("BP_PoliceCar", AssetType.BLUEPRINT, OutputCategory.UNREAL, f"{veh_root}/BP_PoliceCar", "unreal", deps=[body.id]))
        assets.append(cls._asset("BT_PoliceVehicle", AssetType.BEHAVIOR_TREE, OutputCategory.UNREAL, f"{veh_root}/AI/BT_PoliceVehicle", "unreal"))
        assets.append(cls._asset("BB_PoliceVehicle", AssetType.BLACKBOARD, OutputCategory.UNREAL, f"{veh_root}/AI/BB_PoliceVehicle", "unreal"))
        assets.append(cls._asset("PoliceCarVehicle", AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus"))
        assets.append(body)

        # Traffic AI
        assets.append(cls._asset("BT_Traffic", AssetType.BEHAVIOR_TREE, OutputCategory.UNREAL, f"{root}/AI/BT_Traffic", "unreal"))
        assets.append(cls._asset("BB_Traffic", AssetType.BLACKBOARD, OutputCategory.UNREAL, f"{root}/AI/BB_Traffic", "unreal"))
        assets.append(cls._asset("DA_TrafficConfig", AssetType.DATA_ASSET, OutputCategory.UNREAL, f"{root}/Data/DA_TrafficConfig", "unreal"))

        # Wanted system UI
        assets.append(cls._asset("WBP_WantedLevel", AssetType.WIDGET, OutputCategory.UNREAL, "/Game/Police/UI/WBP_WantedLevel", "unreal"))
        assets.append(cls._asset("WBP_PoliceAlert", AssetType.WIDGET, OutputCategory.UNREAL, "/Game/Police/UI/WBP_PoliceAlert", "unreal"))
        assets.append(cls._asset("DT_WantedLevels", AssetType.DATA_TABLE, OutputCategory.UNREAL, f"{root}/Data/DT_WantedLevels", "unreal"))
        assets.append(cls._asset("DA_PursuitConfig", AssetType.DATA_ASSET, OutputCategory.UNREAL, f"{root}/Data/DA_PursuitConfig", "unreal"))

        # Police station (environment)
        assets.append(cls._asset("SM_PoliceStation", AssetType.STATIC_MESH, OutputCategory.UNREAL, "/Game/World/Colaba/Police/SM_PoliceStation", "alpha3d"))
        assets.append(cls._asset("L_Colaba_PoliceStation", AssetType.LEVEL, OutputCategory.UNREAL, "/Game/World/Colaba/Maps/L_Colaba_PoliceStation", "unreal"))

        # Navigation
        assets.append(cls._asset("NavMesh_Colaba", AssetType.NAVIGATION, OutputCategory.UNREAL, "/Game/World/Colaba/Navigation/NavMesh_Colaba", "unreal"))

        # VFX
        assets.append(cls._asset("NS_SirenLights", AssetType.NIAGARA_SYSTEM, OutputCategory.UNREAL, f"{root}/VFX/NS_SirenLights", "unreal"))
        assets.append(cls._asset("NS_Roadblock", AssetType.NIAGARA_SYSTEM, OutputCategory.UNREAL, f"{root}/VFX/NS_Roadblock", "unreal"))

        # C++ gameplay systems
        for cpp_name in ("PursuitComponent", "WantedSystem", "RoadblockManager", "PursuitTest"):
            assets.append(cls._asset(cpp_name, AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus"))

        # Test map for pursuit validation
        assets.append(cls._asset("L_PursuitTest", AssetType.LEVEL, OutputCategory.UNREAL, f"{root}/Maps/L_PursuitTest", "unreal"))
        assets.append(cls._asset("BP_PursuitTestRunner", AssetType.BLUEPRINT, OutputCategory.UNREAL, f"{root}/BP_PursuitTestRunner", "unreal"))

        return FeatureManifest(
            feature_name=prefix,
            description=f"Complete police pursuit feature: {name}",
            category="gameplay",
            assets=assets,
        )

    @classmethod
    def build_feature_manifest(cls, feature_name: str, category: str = "gameplay") -> FeatureManifest:
        """Route to appropriate template builder based on category/name."""
        lower = feature_name.lower()
        if any(k in lower for k in ("pursuit", "wanted", "chase")):
            return cls.build_pursuit_manifest(feature_name)
        if any(k in lower for k in ("character", "officer", "npc", "criminal", "player")):
            return cls.build_character_manifest(feature_name)
        if any(k in lower for k in ("vehicle", "car", "bike", "truck")):
            return cls.build_vehicle_manifest(feature_name)
        # Generic gameplay feature
        prefix = feature_name.replace(" ", "")
        assets = [
            cls._asset(f"BP_{prefix}", AssetType.BLUEPRINT, OutputCategory.UNREAL, f"/Game/{prefix}/BP_{prefix}", "unreal"),
            cls._asset(f"DA_{prefix}", AssetType.DATA_ASSET, OutputCategory.UNREAL, f"/Game/{prefix}/Data/DA_{prefix}", "unreal"),
            cls._asset(f"{prefix}Component", AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus"),
            cls._asset(f"{prefix}DataAsset", AssetType.CPP_CLASS, OutputCategory.SOURCE, provider="ludus"),
        ]
        return FeatureManifest(feature_name=prefix, description=f"Gameplay feature: {feature_name}", category=category, assets=assets)
