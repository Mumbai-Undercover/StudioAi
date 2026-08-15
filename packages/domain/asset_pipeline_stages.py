"""
Asset Studio Pipeline — extended DCC-to-Unreal stages.

AI-generated files are NOT production-ready until they reach PRODUCTION_READY
after Unreal validation and gameplay testing.
"""

from enum import StrEnum

from packages.domain.asset_state import AssetStage


class AssetStudioStage(StrEnum):
    """Full asset studio pipeline stages."""

    PLANNED = "Planned"
    CONCEPT = "Concept"
    GENERATED = "Generated"
    MESH_VALIDATION = "Mesh Validation"
    RETOPOLOGY = "Retopology"
    UV = "UV"
    TEXTURE = "Texture"
    MATERIAL = "Material"
    RIG = "Rig"
    ANIMATION = "Animation"
    LOD = "LOD"
    COLLISION = "Collision"
    UNREAL_IMPORT = "Unreal Import"
    UNREAL_VALIDATION = "Unreal Validation"
    GAMEPLAY_TEST = "Gameplay Test"
    QA = "QA"
    PRODUCTION_READY = "Production Ready"
    FAILED = "Failed"


STUDIO_STAGE_ORDER: list[AssetStudioStage] = [
    AssetStudioStage.PLANNED,
    AssetStudioStage.CONCEPT,
    AssetStudioStage.GENERATED,
    AssetStudioStage.MESH_VALIDATION,
    AssetStudioStage.RETOPOLOGY,
    AssetStudioStage.UV,
    AssetStudioStage.TEXTURE,
    AssetStudioStage.MATERIAL,
    AssetStudioStage.RIG,
    AssetStudioStage.ANIMATION,
    AssetStudioStage.LOD,
    AssetStudioStage.COLLISION,
    AssetStudioStage.UNREAL_IMPORT,
    AssetStudioStage.UNREAL_VALIDATION,
    AssetStudioStage.GAMEPLAY_TEST,
    AssetStudioStage.QA,
    AssetStudioStage.PRODUCTION_READY,
]


def studio_stage_progress(stage: AssetStudioStage) -> float:
    if stage == AssetStudioStage.FAILED:
        return 0.0
    try:
        return (STUDIO_STAGE_ORDER.index(stage) + 1) / len(STUDIO_STAGE_ORDER)
    except ValueError:
        return 0.0


def is_production_ready(stage: AssetStudioStage) -> bool:
    return stage == AssetStudioStage.PRODUCTION_READY


def is_ai_generated_only(stage: AssetStudioStage) -> bool:
    """True if asset has only been AI-generated, not verified in Unreal."""
    try:
        return STUDIO_STAGE_ORDER.index(stage) <= STUDIO_STAGE_ORDER.index(AssetStudioStage.GENERATED)
    except ValueError:
        return True


# Map legacy AssetStage → AssetStudioStage
LEGACY_TO_STUDIO: dict[AssetStage, AssetStudioStage] = {
    AssetStage.PLANNED: AssetStudioStage.PLANNED,
    AssetStage.CONCEPT: AssetStudioStage.CONCEPT,
    AssetStage.GENERATED: AssetStudioStage.GENERATED,
    AssetStage.VALIDATED: AssetStudioStage.MESH_VALIDATION,
    AssetStage.PROCESSED: AssetStudioStage.RETOPOLOGY,
    AssetStage.UNREAL_IMPORTED: AssetStudioStage.UNREAL_IMPORT,
    AssetStage.UNREAL_ASSET_CREATED: AssetStudioStage.UNREAL_VALIDATION,
    AssetStage.INTEGRATED: AssetStudioStage.GAMEPLAY_TEST,
    AssetStage.TESTED: AssetStudioStage.GAMEPLAY_TEST,
    AssetStage.QA: AssetStudioStage.QA,
    AssetStage.VERIFIED: AssetStudioStage.UNREAL_VALIDATION,
    AssetStage.PRODUCTION_READY: AssetStudioStage.PRODUCTION_READY,
    AssetStage.FAILED: AssetStudioStage.FAILED,
}
