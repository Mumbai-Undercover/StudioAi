"""
StudioAI Content Production Architecture — canonical spec.

StudioAI must produce real Unreal content, not just C++ scaffolding.
Only VERIFIED assets in Unreal count toward milestone progress.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class OutputTypeGroup(BaseModel):
    id: str
    label: str
    items: list[str] = Field(default_factory=list)
    counts_toward_playable: bool = False


class PipelineStep(BaseModel):
    id: str
    label: str
    description: str = ""


class AdapterContract(BaseModel):
    adapter: str
    operations: list[str] = Field(default_factory=lambda: ["CREATE", "IMPORT", "EXPORT", "STATUS", "VALIDATE", "ERROR", "RETRY"])


class ManifestExample(BaseModel):
    feature: str
    tree: str


class ImplementationStatus(BaseModel):
    component: str
    status: str  # IMPLEMENTED | PARTIAL | MISSING
    detail: str = ""


# ── Two fundamental output types ─────────────────────────────────────────────

SOURCE_OUTPUT_TYPES = OutputTypeGroup(
    id="source",
    label="Source / Production Files",
    items=[
        "C++", "Blueprint source/config", "JSON", "Data", "Textures",
        "FBX", "OBJ", "GLB/GLTF", "WAV", "PNG", "EXR",
        "Animation files", "Material textures",
    ],
)

UNREAL_OUTPUT_TYPES = OutputTypeGroup(
    id="unreal",
    label="Actual Unreal Content",
    counts_toward_playable=True,
    items=[
        ".uasset", ".umap", "Blueprint Classes", "Materials", "Material Instances",
        "Static Meshes", "Skeletal Meshes", "Animation Sequences", "Animation Blueprints",
        "Data Assets", "Data Tables", "Niagara Systems", "Sound Waves", "Widgets",
        "Behavior Trees", "Blackboards", "AI Controllers", "Navigation setup",
        "Level assets", "World Partition data",
    ],
)

FOUR_OUTPUT_LAYERS = [
    {"id": "design", "label": "DESIGN OUTPUT", "description": "GDD, specs, feature definitions — does NOT count as complete"},
    {"id": "source", "label": "SOURCE / PRODUCTION OUTPUT", "description": "C++, FBX, textures, staging files — not playable alone"},
    {"id": "unreal", "label": "UNREAL CONTENT OUTPUT", "description": "Real .uasset files created by Unreal Editor automation"},
    {"id": "verified", "label": "VERIFIED GAMEPLAY OUTPUT", "description": "Ground-truth verified, tested, production-ready — ONLY this counts"},
]

# ── Asset factory pipeline ───────────────────────────────────────────────────

ASSET_FACTORY_PIPELINE: list[PipelineStep] = [
    PipelineStep(id="game_design", label="GAME DESIGN", description="Feature scope and acceptance criteria"),
    PipelineStep(id="feature_spec", label="FEATURE SPECIFICATION", description="Complete asset and system requirements"),
    PipelineStep(id="dependency_analysis", label="DEPENDENCY ANALYSIS", description="Feature dependency graph"),
    PipelineStep(id="asset_manifest", label="ASSET MANIFEST", description="Every required asset listed before generation"),
    PipelineStep(id="generate_source", label="GENERATE SOURCE ASSETS", description="Alpha3D, Cascadeur, C++ stubs"),
    PipelineStep(id="validate", label="VALIDATE ASSETS", description="Topology, UV, rig, material checks"),
    PipelineStep(id="import_unreal", label="IMPORT INTO UNREAL", description="FBX/GLB/textures via Unreal bridge"),
    PipelineStep(id="create_uassets", label="CREATE UASSETS", description="Editor creates and saves real Unreal assets"),
    PipelineStep(id="create_blueprints", label="CREATE BLUEPRINTS", description="BP, ABP, AI Controller, BT, BB"),
    PipelineStep(id="create_data", label="CREATE DATA ASSETS", description="DA, DT, config assets"),
    PipelineStep(id="wire_systems", label="WIRE SYSTEMS", description="Components, references, level placement"),
    PipelineStep(id="build", label="BUILD", description="Compile C++ and Blueprints"),
    PipelineStep(id="automated_test", label="AUTOMATED TEST", description="Smoke tests in test map"),
    PipelineStep(id="visual_validation", label="VISUAL VALIDATION", description="Screenshots, spawn verification"),
    PipelineStep(id="production_ready", label="PRODUCTION READY", description="Verified in Unreal — counts toward milestone"),
]

# ── 3D character pipeline (25 steps) ─────────────────────────────────────────

CHARACTER_3D_PIPELINE: list[str] = [
    "Create character specification", "Generate concept", "Generate 3D model", "Download model",
    "Send to Blender", "Validate topology", "Retopology if required", "UV", "Materials",
    "Generate/attach skeleton", "Create animations", "Generate LODs", "Generate collision/physics",
    "Export", "Send to Unreal", "Import", "Create Character Blueprint", "Create Animation Blueprint",
    "Create AI Controller", "Create Behavior Tree", "Compile", "Spawn in test map", "Run test",
    "Screenshot/visual verification", "Mark READY",
]

# ── Production adapters ──────────────────────────────────────────────────────

PRODUCTION_ADAPTERS: list[AdapterContract] = [
    AdapterContract(adapter="Alpha3D"),
    AdapterContract(adapter="Blender"),
    AdapterContract(adapter="ZBrush"),
    AdapterContract(adapter="Houdini"),
    AdapterContract(adapter="Cascadeur"),
    AdapterContract(adapter="Unreal Engine"),
]

# ── Manifest examples ──────────────────────────────────────────────────────────

MANIFEST_EXAMPLES: list[ManifestExample] = [
    ManifestExample(
        feature="Police Officer",
        tree="""POLICE OFFICER
Required assets
CHARACTER
├── SK_PoliceOfficer
├── SK_PoliceOfficer_Skeleton
├── PHYS_PoliceOfficer
├── M_PoliceOfficer / MI_PoliceUniform
├── T_PoliceFace / T_PoliceBody / T_PoliceUniform
├── ANIMATIONS (Idle, Walk, Run, Aim, Shoot, Arrest, Death)
├── BLUEPRINTS (BP_PoliceOfficer, BP_PoliceAIController, ABP_PoliceOfficer)
├── AI (BB_Police, BT_Police)
└── DATA (DA_PoliceOfficer)""",
    ),
    ManifestExample(
        feature="Police Vehicle",
        tree="""BP_PoliceVehicle
├── SM_PoliceVehicle + 4 Wheels
├── M_PoliceVehicle / MI_PoliceVehicle
├── T_PoliceVehicle_Body / Decals / Lights
├── Physics / Collision / VehicleSetup / Siren / PoliceLights
├── AI (BT_PoliceVehicle, BB_PoliceVehicle)
└── Audio (Engine, Siren, Horn)""",
    ),
]

# ── Unreal bridge capabilities ─────────────────────────────────────────────────

UNREAL_BRIDGE_CAPABILITIES: list[str] = [
    "Import Asset", "Create Blueprint", "Create Material", "Create Data Asset",
    "Create Widget", "Create Level", "Spawn Actor", "Compile", "Save", "Build", "Test",
]

CRITICAL_RULES: list[str] = [
    "C++ alone does NOT create a usable character or vehicle.",
    "StudioAI must NOT fabricate .uasset files outside Unreal Editor.",
    "Create Asset Manifest BEFORE any generation begins.",
    "Unreal Editor + StudioAI plugin is the final authority for .uasset creation.",
    "Only VERIFIED assets count toward milestone progress — not AI responses or staged files.",
    "Fix Unreal content pipeline before adding more gameplay systems.",
    "Start with Colaba Vertical Slice — do not attempt full MMR generation.",
]

VERTICAL_SLICE_FLOW: list[str] = [
    "Game Start", "Main Menu", "Character", "Lobby", "Loading", "Colaba",
    "Player", "NPCs", "Vehicles", "Police", "Criminal", "Mission",
    "Police Pursuit", "Mission Complete", "Save",
]

COLABA_MINIMUM_ASSETS: dict[str, list[str]] = {
    "Player": ["1 Character", "1 Skeleton", "10–20 Animations", "ABP", "Character BP"],
    "NPC": ["3–5 archetypes", "Basic locomotion", "Basic interaction"],
    "Police": ["2 characters", "1 vehicle", "Police AI", "Wanted system", "Siren", "Arrest"],
    "Criminal": ["2 archetypes", "1 vehicle", "Criminal AI", "Basic combat"],
    "World": ["Roads", "Buildings", "Props", "Traffic", "Police station", "Hideout"],
    "UI": ["Main menu", "Character creation", "Lobby", "Loading", "HUD", "Wanted", "Mission UI"],
    "Gameplay": ["Player controller", "Vehicle system", "Mission system", "Police pursuit", "Save/load"],
}


def get_content_production_architecture() -> dict[str, Any]:
    return {
        "title": "TRUE UNREAL GAME CONTENT PRODUCTION SYSTEM",
        "objective": (
            "StudioAI evolves from AI planning/code-generation into an AI-driven Unreal Engine "
            "production pipeline that creates, imports, integrates, tests and verifies real assets."
        ),
        "critical_rules": CRITICAL_RULES,
        "four_output_layers": FOUR_OUTPUT_LAYERS,
        "source_output_types": SOURCE_OUTPUT_TYPES.model_dump(),
        "unreal_output_types": UNREAL_OUTPUT_TYPES.model_dump(),
        "asset_factory_pipeline": [s.model_dump() for s in ASSET_FACTORY_PIPELINE],
        "character_3d_pipeline": CHARACTER_3D_PIPELINE,
        "production_adapters": [a.model_dump() for a in PRODUCTION_ADAPTERS],
        "manifest_examples": [m.model_dump() for m in MANIFEST_EXAMPLES],
        "unreal_bridge_capabilities": UNREAL_BRIDGE_CAPABILITIES,
        "unreal_project": r"L:\MumbaiUndercover\MumbaiUndercover\MumbaiUndercover.uproject",
        "unreal_plugin_path": r"L:\MumbaiUndercover\MumbaiUndercover\Plugins\StudioAI",
        "vertical_slice_flow": VERTICAL_SLICE_FLOW,
        "colaba_minimum_assets": COLABA_MINIMUM_ASSETS,
        "verified_feature_factory_steps": [
            "ANALYZE", "CREATE MANIFEST", "GENERATE MISSING ASSETS",
            "BUILD FEATURE", "IMPORT TO UNREAL", "TEST IN UNREAL", "VERIFY", "MARK PRODUCTION READY",
        ],
    }
