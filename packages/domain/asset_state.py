"""
Asset lifecycle state machine for StudioAI Unreal content production.

Tracks every asset from planning through verified production readiness.
"""

from enum import StrEnum


class AssetStage(StrEnum):
    """Canonical asset pipeline stages."""

    PLANNED = "PLANNED"
    CONCEPT = "CONCEPT"
    GENERATED = "GENERATED"
    VALIDATED = "VALIDATED"
    PROCESSED = "PROCESSED"
    UNREAL_IMPORTED = "UNREAL_IMPORTED"
    UNREAL_ASSET_CREATED = "UNREAL_ASSET_CREATED"
    INTEGRATED = "INTEGRATED"
    TESTED = "TESTED"
    QA = "QA"
    VERIFIED = "VERIFIED"
    PRODUCTION_READY = "PRODUCTION_READY"
    FAILED = "FAILED"


# Ordered progression for progress calculation
STAGE_ORDER: list[AssetStage] = [
    AssetStage.PLANNED,
    AssetStage.CONCEPT,
    AssetStage.GENERATED,
    AssetStage.VALIDATED,
    AssetStage.PROCESSED,
    AssetStage.UNREAL_IMPORTED,
    AssetStage.UNREAL_ASSET_CREATED,
    AssetStage.INTEGRATED,
    AssetStage.TESTED,
    AssetStage.QA,
    AssetStage.VERIFIED,
    AssetStage.PRODUCTION_READY,
]


def stage_progress(stage: AssetStage) -> float:
    """Return 0.0–1.0 progress for a given stage."""
    if stage == AssetStage.FAILED:
        return 0.0
    try:
        idx = STAGE_ORDER.index(stage)
        return (idx + 1) / len(STAGE_ORDER)
    except ValueError:
        return 0.0


def advance_stage(current: AssetStage) -> AssetStage:
    """Advance to the next stage, or stay at PRODUCTION_READY."""
    if current == AssetStage.FAILED:
        return AssetStage.FAILED
    try:
        idx = STAGE_ORDER.index(current)
        if idx + 1 < len(STAGE_ORDER):
            return STAGE_ORDER[idx + 1]
        return AssetStage.PRODUCTION_READY
    except ValueError:
        return AssetStage.PLANNED


def can_advance(current: AssetStage, target: AssetStage) -> bool:
    """Check if target stage is reachable from current."""
    if current == AssetStage.FAILED:
        return False
    try:
        return STAGE_ORDER.index(target) > STAGE_ORDER.index(current)
    except ValueError:
        return False
