"""
StudioAI Feature Workflow — canonical pipeline every feature follows.

PLAN → DESIGN → GENERATE → BUILD → INTEGRATE → TEST → UNREAL VERIFY → QA → APPROVE

Only APPROVE (production-ready + verified in Unreal) counts toward milestone progress.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from packages.domain.asset_state import AssetStage


class FeatureWorkflowStage(StrEnum):
    PLAN = "PLAN"
    DESIGN = "DESIGN"
    GENERATE = "GENERATE"
    BUILD = "BUILD"
    INTEGRATE = "INTEGRATE"
    TEST = "TEST"
    UNREAL_VERIFY = "UNREAL VERIFY"
    QA = "QA"
    APPROVE = "APPROVE"


class FeatureWorkflowStep(BaseModel):
    id: str
    label: str
    description: str = ""
    nav_target: str = ""


FEATURE_WORKFLOW_STEPS: list[FeatureWorkflowStep] = [
    FeatureWorkflowStep(
        id="plan",
        label="PLAN",
        description="Scope feature, dependencies, manifest, acceptance criteria",
        nav_target="features",
    ),
    FeatureWorkflowStep(
        id="design",
        label="DESIGN",
        description="GDD specs, wireframes, asset definitions, technical design",
        nav_target="documentation",
    ),
    FeatureWorkflowStep(
        id="generate",
        label="GENERATE",
        description="AI/DCC source generation — Alpha3D, Cascadeur, C++ stubs",
        nav_target="pipeline",
    ),
    FeatureWorkflowStep(
        id="build",
        label="BUILD",
        description="Process, compile, retopo, rig, material — production build",
        nav_target="assets",
    ),
    FeatureWorkflowStep(
        id="integrate",
        label="INTEGRATE",
        description="Import into Unreal, wire Blueprints, place in level",
        nav_target="unreal",
    ),
    FeatureWorkflowStep(
        id="test",
        label="TEST",
        description="Unit tests, automation, gameplay smoke test",
        nav_target="qa",
    ),
    FeatureWorkflowStep(
        id="unreal_verify",
        label="UNREAL VERIFY",
        description="Ground truth scan — real .uasset exists at expected Content path",
        nav_target="unreal",
    ),
    FeatureWorkflowStep(
        id="qa",
        label="QA",
        description="Validation, acceptance criteria, regression checks",
        nav_target="qa",
    ),
    FeatureWorkflowStep(
        id="approve",
        label="APPROVE",
        description="Producer sign-off — feature counts toward verified milestone progress",
        nav_target="producer",
    ),
]

FEATURE_STAGE_ORDER: list[FeatureWorkflowStage] = list(FeatureWorkflowStage)


# Map legacy asset stages → feature workflow stage
ASSET_TO_FEATURE: dict[AssetStage, FeatureWorkflowStage] = {
    AssetStage.PLANNED: FeatureWorkflowStage.PLAN,
    AssetStage.CONCEPT: FeatureWorkflowStage.DESIGN,
    AssetStage.GENERATED: FeatureWorkflowStage.GENERATE,
    AssetStage.VALIDATED: FeatureWorkflowStage.GENERATE,
    AssetStage.PROCESSED: FeatureWorkflowStage.BUILD,
    AssetStage.UNREAL_IMPORTED: FeatureWorkflowStage.INTEGRATE,
    AssetStage.UNREAL_ASSET_CREATED: FeatureWorkflowStage.UNREAL_VERIFY,
    AssetStage.INTEGRATED: FeatureWorkflowStage.INTEGRATE,
    AssetStage.TESTED: FeatureWorkflowStage.TEST,
    AssetStage.QA: FeatureWorkflowStage.QA,
    AssetStage.VERIFIED: FeatureWorkflowStage.UNREAL_VERIFY,
    AssetStage.PRODUCTION_READY: FeatureWorkflowStage.APPROVE,
    AssetStage.FAILED: FeatureWorkflowStage.PLAN,
}


def feature_stage_progress(stage: FeatureWorkflowStage) -> float:
    idx = FEATURE_STAGE_ORDER.index(stage)
    return (idx + 1) / len(FEATURE_STAGE_ORDER)


def map_asset_stage(stage: AssetStage) -> FeatureWorkflowStage:
    return ASSET_TO_FEATURE.get(stage, FeatureWorkflowStage.PLAN)


def get_feature_workflow() -> dict[str, Any]:
    return {
        "title": "FEATURE PIPELINE",
        "principle": (
            "Every feature uses the same verified pipeline. "
            "AI-generated output alone does not count — only APPROVE after Unreal verification."
        ),
        "stages": [s.model_dump() for s in FEATURE_WORKFLOW_STEPS],
    }
