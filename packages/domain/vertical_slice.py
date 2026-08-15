"""
Colaba Vertical Slice — minimum asset set for first playable build.

Do NOT attempt to generate the complete MMR. Only assets required for:
Game Startup → Main Menu → Character → Lobby → Loading → Colaba →
Player → NPCs → Vehicles → Police → Criminal → Mission →
Police Pursuit → Mission Result → Save/Load
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from packages.domain.asset_manifest import FeatureManifest, ManifestBuilder


class SliceFeature(BaseModel):
    """A feature within the vertical slice."""

    name: str
    category: str = "gameplay"
    description: str = ""
    depends_on: list[str] = Field(default_factory=list)


COLABA_VERTICAL_SLICE_FEATURES: list[SliceFeature] = [
    SliceFeature(name="Player Character", category="character", description="1 player character with skeleton, 10-20 core animations"),
    SliceFeature(name="Player Controller", category="gameplay", description="Input, camera, possession", depends_on=["Player Character"]),
    SliceFeature(name="Main Menu", category="ui", description="Main menu widget"),
    SliceFeature(name="Character Creation", category="ui", description="Character creation screen", depends_on=["Player Character"]),
    SliceFeature(name="Lobby", category="ui", description="Multiplayer lobby"),
    SliceFeature(name="Loading Screen", category="ui", description="Level loading screen"),
    SliceFeature(name="Colaba World", category="world", description="Colaba district level with roads, buildings, props"),
    SliceFeature(name="Street NPC", category="character", description="3-5 NPC archetypes with basic locomotion", depends_on=["Colaba World"]),
    SliceFeature(name="Traffic System", category="gameplay", description="Basic traffic AI", depends_on=["Colaba World"]),
    SliceFeature(name="Street Furniture", category="prop", description="Benches, signs, lamps", depends_on=["Colaba World"]),
    SliceFeature(name="Police Officer", category="character", description="2 police character archetypes"),
    SliceFeature(name="Police Vehicle", category="vehicle", description="1 police car with siren and lights"),
    SliceFeature(name="Police AI", category="ai", description="Police AI controller, BT, BB, wanted system", depends_on=["Police Officer", "Police Vehicle"]),
    SliceFeature(name="Criminal Character", category="character", description="2 criminal archetypes"),
    SliceFeature(name="Criminal Vehicle", category="vehicle", description="1 criminal vehicle"),
    SliceFeature(name="Criminal AI", category="ai", description="Criminal AI and basic combat", depends_on=["Criminal Character"]),
    SliceFeature(name="Mission System", category="gameplay", description="Mission objectives and tracking"),
    SliceFeature(name="Police Pursuit", category="gameplay", description="Police pursuit feature", depends_on=["Police AI", "Police Vehicle", "Traffic System"]),
    SliceFeature(name="Police Station", category="building", description="Colaba police station", depends_on=["Colaba World"]),
    SliceFeature(name="Criminal Hideout", category="building", description="Criminal hideout location", depends_on=["Colaba World"]),
    SliceFeature(name="HUD", category="ui", description="In-game HUD"),
    SliceFeature(name="Wanted Level UI", category="ui", description="Wanted level display", depends_on=["Police AI"]),
    SliceFeature(name="Mission UI", category="ui", description="Mission objectives UI", depends_on=["Mission System"]),
    SliceFeature(name="Save Load", category="gameplay", description="Save/load system"),
    SliceFeature(name="Day Night", category="world", description="Day/night cycle", depends_on=["Colaba World"]),
    SliceFeature(name="Basic Weather", category="world", description="Monsoon weather", depends_on=["Colaba World"]),
]


class VerticalSlicePlan(BaseModel):
    """Complete plan for the Colaba vertical slice."""

    name: str = "MUMBAI UNDERCOVER — COLABA VERTICAL SLICE"
    features: list[SliceFeature] = Field(default_factory=lambda: list(COLABA_VERTICAL_SLICE_FEATURES))

    def build_all_manifests(self) -> list[FeatureManifest]:
        """Generate asset manifests for every slice feature."""
        manifests: list[FeatureManifest] = []
        for feat in self.features:
            manifests.append(ManifestBuilder.build_feature_manifest(feat.name, feat.category))
        return manifests

    def dependency_tree(self) -> dict[str, list[str]]:
        """Return feature dependency adjacency list."""
        return {f.name: f.depends_on for f in self.features}

    def summary(self) -> dict:
        manifests = self.build_all_manifests()
        total_assets = sum(m.total_count for m in manifests)
        return {
            "name": self.name,
            "feature_count": len(self.features),
            "total_assets": total_assets,
            "features": [f.name for f in self.features],
        }
