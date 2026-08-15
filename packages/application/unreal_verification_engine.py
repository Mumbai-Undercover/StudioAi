"""
Unreal Verification Engine — extended ground truth for Production OS.

Tracks C++ compilation, Blueprints, maps, actors, materials, collision,
navigation, world partition, AI, gameplay, automation tests, performance.
Only VERIFIED work counts toward completion.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from packages.application.unreal_ground_truth import UnrealGroundTruthScanner


class VerificationCategory(BaseModel):
    name: str
    status: str = "UNKNOWN"  # OK, INCOMPLETE, MISSING, ERROR
    verified: bool = False
    details: str = ""
    count: int = 0


class UnrealVerificationReport(BaseModel):
    """Full Unreal project verification report."""

    overall_verified_pct: float = 0.0
    categories: list[VerificationCategory] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    content_asset_count: int = 0
    map_count: int = 0


class UnrealVerificationEngine(UnrealGroundTruthScanner):
    """Extended ground truth scanner with category-level verification."""

    def scan_project(self) -> UnrealVerificationReport:
        categories: list[VerificationCategory] = []
        errors: list[str] = []
        warnings: list[str] = []

        tree = self.scan_content_tree()
        assets = tree.get("assets", [])
        content_count = tree.get("total_assets", 0)

        # Categorize assets by type/name patterns
        # Use the dedicated map_count key (uncapped) as the authoritative source
        map_count_authoritative = tree.get("map_count", 0)
        maps = [a for a in assets if a.get("type") == ".umap"]
        # Prefer the uncapped count; fall back to the filtered list
        effective_map_count = max(map_count_authoritative, len(maps))
        map_names = ", ".join(a["name"] for a in maps[:8]) if maps else ""

        blueprints = [a for a in assets if "BP_" in a.get("name", "")]
        materials = [a for a in assets if a.get("name", "").startswith(("M_", "MI_"))]
        meshes = [a for a in assets if a.get("name", "").startswith(("SM_", "SK_"))]
        ai_assets = [a for a in assets if any(k in a.get("name", "") for k in ("BT_", "BB_", "AIC_", "AI_"))]

        categories.append(VerificationCategory(
            name="Assets", status="OK" if content_count > 0 else "MISSING",
            verified=content_count > 0, count=content_count,
            details=f"{content_count} .uasset/.umap files in Content/",
        ))
        categories.append(VerificationCategory(
            name="Maps", status="OK" if effective_map_count > 0 else "MISSING",
            verified=effective_map_count > 0, count=effective_map_count,
            details=map_names if map_names else ("No .umap files found in Content/" if effective_map_count == 0 else f"{effective_map_count} maps"),
        ))
        categories.append(VerificationCategory(
            name="Blueprints", status="OK" if blueprints else "INCOMPLETE",
            verified=len(blueprints) >= 3, count=len(blueprints),
        ))
        categories.append(VerificationCategory(
            name="Materials", status="OK" if materials else "MISSING",
            verified=len(materials) > 0, count=len(materials),
        ))
        categories.append(VerificationCategory(
            name="Meshes", status="OK" if meshes else "MISSING",
            verified=len(meshes) > 0, count=len(meshes),
        ))
        categories.append(VerificationCategory(
            name="AI", status="OK" if ai_assets else "INCOMPLETE",
            verified=len(ai_assets) >= 2, count=len(ai_assets),
        ))

        # Check Source folder for C++ compilation evidence
        source_dir = self.game_root / "Source"
        cpp_files = list(source_dir.rglob("*.cpp")) if source_dir.exists() else []
        categories.append(VerificationCategory(
            name="C++ Compilation",
            status="OK" if cpp_files else "MISSING",
            verified=len(cpp_files) > 10,
            count=len(cpp_files),
            details=f"{len(cpp_files)} C++ source files",
        ))

        # Pending Unreal commands = warnings
        from packages.integrations.unreal.bridge import UnrealAutomationBridge
        stats = UnrealAutomationBridge(self.game_root).queue_stats()
        if stats["total_pending"] > 0:
            dup = stats["duplicate_count"]
            unique = stats["unique_pending"]
            msg = f"{unique} unique Unreal commands pending ({stats['total_pending']} total"
            if dup:
                msg += f", {dup} duplicates"
            msg += ") — open Unreal Editor with StudioAI plugin"
            warnings.append(msg)
            categories.append(VerificationCategory(
                name="Unreal Integration", status="INCOMPLETE", verified=False,
                details=msg,
            ))
        else:
            categories.append(VerificationCategory(
                name="Unreal Integration", status="OK", verified=True,
            ))

        # Placeholders for runtime-only checks
        for name in ("Collision", "Navigation", "World Partition", "Gameplay", "Automation Tests", "Performance"):
            categories.append(VerificationCategory(name=name, status="UNKNOWN", verified=False, details="Requires Unreal Editor runtime scan"))

        verified_count = sum(1 for c in categories if c.verified)
        total = len(categories)
        overall = round(verified_count / total * 100, 1) if total else 0.0

        return UnrealVerificationReport(
            overall_verified_pct=overall,
            categories=categories,
            errors=errors,
            warnings=warnings,
            content_asset_count=content_count,
            map_count=len(maps),
        )
