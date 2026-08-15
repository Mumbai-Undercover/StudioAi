"""
Colaba Minimum Playable Assets — spec section 22 checklist.

Tracks every asset category required for the first end-to-end playable slice.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class PlayableCategory(StrEnum):
    PLAYER = "PLAYER"
    NPC = "NPC"
    POLICE = "POLICE"
    CRIMINAL = "CRIMINAL"
    WORLD = "WORLD"
    UI = "UI"
    GAMEPLAY = "GAMEPLAY"


class PlayableAssetItem(BaseModel):
    name: str
    category: PlayableCategory
    required: bool = True
    verified: bool = False
    unreal_path: str = ""
    notes: str = ""


# Minimum first playable assets (spec section 22)
COLABA_PLAYABLE_CHECKLIST: list[PlayableAssetItem] = [
    # PLAYER
    PlayableAssetItem(name="Player character", category=PlayableCategory.PLAYER),
    PlayableAssetItem(name="Skeleton", category=PlayableCategory.PLAYER),
    PlayableAssetItem(name="Core animations", category=PlayableCategory.PLAYER),
    PlayableAssetItem(name="Animation Blueprint", category=PlayableCategory.PLAYER),
    PlayableAssetItem(name="Character Blueprint", category=PlayableCategory.PLAYER),
    PlayableAssetItem(name="Camera", category=PlayableCategory.PLAYER),
    PlayableAssetItem(name="Input", category=PlayableCategory.PLAYER),
    # NPC
    PlayableAssetItem(name="Civilian archetypes", category=PlayableCategory.NPC),
    PlayableAssetItem(name="Locomotion", category=PlayableCategory.NPC),
    PlayableAssetItem(name="Interaction", category=PlayableCategory.NPC),
    PlayableAssetItem(name="Basic AI", category=PlayableCategory.NPC),
    # POLICE
    PlayableAssetItem(name="Police characters", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Police vehicle", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Police AI", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Wanted system", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Pursuit system", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Siren", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Police UI", category=PlayableCategory.POLICE),
    PlayableAssetItem(name="Arrest behavior", category=PlayableCategory.POLICE),
    # CRIMINAL
    PlayableAssetItem(name="Criminal archetypes", category=PlayableCategory.CRIMINAL),
    PlayableAssetItem(name="Criminal AI", category=PlayableCategory.CRIMINAL),
    PlayableAssetItem(name="Criminal vehicle", category=PlayableCategory.CRIMINAL),
    PlayableAssetItem(name="Basic combat", category=PlayableCategory.CRIMINAL),
    PlayableAssetItem(name="Hideout", category=PlayableCategory.CRIMINAL),
    # WORLD
    PlayableAssetItem(name="Roads", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Buildings", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Props", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Traffic", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Police station", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Criminal hideout", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Interiors", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Lighting", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Navigation", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="Audio", category=PlayableCategory.WORLD),
    PlayableAssetItem(name="VFX", category=PlayableCategory.WORLD),
    # UI
    PlayableAssetItem(name="Startup", category=PlayableCategory.UI),
    PlayableAssetItem(name="Main menu", category=PlayableCategory.UI),
    PlayableAssetItem(name="Character creation", category=PlayableCategory.UI),
    PlayableAssetItem(name="Lobby", category=PlayableCategory.UI),
    PlayableAssetItem(name="Loading screen", category=PlayableCategory.UI),
    PlayableAssetItem(name="HUD", category=PlayableCategory.UI),
    PlayableAssetItem(name="Mission UI", category=PlayableCategory.UI),
    PlayableAssetItem(name="Wanted UI", category=PlayableCategory.UI),
    PlayableAssetItem(name="Pause", category=PlayableCategory.UI),
    PlayableAssetItem(name="Results", category=PlayableCategory.UI),
    # GAMEPLAY
    PlayableAssetItem(name="Player controller", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="Vehicle", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="NPC", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="Mission", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="Police pursuit", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="Save/load", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="Day/night", category=PlayableCategory.GAMEPLAY),
    PlayableAssetItem(name="Basic weather", category=PlayableCategory.GAMEPLAY),
]


class ColabaPlayableTracker:
    """Tracks Colaba minimum playable asset verification."""

    def __init__(self, checklist: list[PlayableAssetItem] | None = None) -> None:
        self.checklist = checklist or list(COLABA_PLAYABLE_CHECKLIST)

    def summary(self) -> dict:
        total = len(self.checklist)
        verified = sum(1 for i in self.checklist if i.verified)
        by_cat: dict[str, dict] = {}
        for item in self.checklist:
            cat = item.category.value
            if cat not in by_cat:
                by_cat[cat] = {"total": 0, "verified": 0, "items": []}
            by_cat[cat]["total"] += 1
            if item.verified:
                by_cat[cat]["verified"] += 1
            by_cat[cat]["items"].append(item.model_dump())

        return {
            "milestone": "COLABA VERTICAL SLICE",
            "total_required": total,
            "total_verified": verified,
            "verified_pct": round(verified / total * 100, 1) if total else 0.0,
            "is_playable": verified >= total * 0.8,
            "by_category": by_cat,
            "missing": [i.name for i in self.checklist if not i.verified],
        }

    def apply_ground_truth(self, verified_names: set[str]) -> None:
        """Mark items verified when Unreal ground truth confirms them."""
        for item in self.checklist:
            if any(v.lower() in item.name.lower() or item.name.lower() in v.lower() for v in verified_names):
                item.verified = True
