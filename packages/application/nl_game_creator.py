"""
Natural Language Game Creator — spec section 16.

Understand request → decompose → manifest → generate → import → integrate → verify → report.
Does NOT simply return code.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field

from packages.application.activity_log import ActivityLog, ActivityType
from packages.application.asset_production_engine import AssetProductionEngine
from packages.application.backup_manager import BackupManager
from packages.application.unreal_ground_truth import UnrealGroundTruthScanner
from packages.domain.asset_manifest import ManifestBuilder


class NLRequestAnalysis(BaseModel):
    original_request: str
    feature_name: str
    systems: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    estimated_assets: int = 0


class NLGameCreatorResult(BaseModel):
    status: str
    analysis: NLRequestAnalysis
    manifest_summary: dict[str, Any] = Field(default_factory=dict)
    missing_assets: list[str] = Field(default_factory=list)
    production_result: dict[str, Any] | None = None
    verified_pct: float = 0.0
    report: str = ""


class NLGameCreator:
    """
    Orchestrates full NL → verified Unreal feature pipeline.
    Wraps AssetProductionEngine — does not duplicate generation logic.
    """

    SYSTEM_KEYWORDS: dict[str, list[str]] = {
        "character": ["npc", "character", "boss", "officer", "civilian", "criminal", "player"],
        "vehicle": ["vehicle", "car", "bike", "truck", "drive"],
        "ai": ["ai", "behavior", "patrol", "pursuit", "wanted", "traffic"],
        "combat": ["weapon", "combat", "fight", "shoot", "health"],
        "dialogue": ["dialogue", "conversation", "talk", "speak"],
        "world": ["hideout", "station", "building", "map", "district", "world"],
        "ui": ["ui", "menu", "hud", "screen", "widget"],
        "mission": ["mission", "quest", "objective"],
    }

    def __init__(self, game_root: str | None = None) -> None:
        self.game_root = game_root
        self.engine = AssetProductionEngine(game_root)
        self.ground_truth = UnrealGroundTruthScanner(game_root)
        self.activity = ActivityLog()
        self.backup = BackupManager()

    def analyze_request(self, request: str) -> NLRequestAnalysis:
        """Step 1-2: Understand and decompose request."""
        lower = request.lower()
        systems: list[str] = []
        for system, keywords in self.SYSTEM_KEYWORDS.items():
            if any(kw in lower for kw in keywords):
                systems.append(system)

        if not systems:
            systems = ["gameplay"]

        # Derive feature name from request
        feature_name = self._derive_feature_name(request)
        manifest = ManifestBuilder.build_feature_manifest(feature_name, systems[0])
        deps = manifest.dependency_graph().get("roots", [])

        return NLRequestAnalysis(
            original_request=request,
            feature_name=feature_name,
            systems=systems,
            dependencies=deps if isinstance(deps, list) else [],
            estimated_assets=manifest.total_count,
        )

    def create_from_request(self, request: str, generate: bool = False) -> NLGameCreatorResult:
        """
        Full pipeline: analyze → manifest → (optional) generate → verify → report.
        """
        self.backup.create_checkpoint("nl_game_creator")
        self.activity.log(f"NL request received: {request[:80]}", ActivityType.INFO)

        analysis = self.analyze_request(request)
        category = analysis.systems[0] if analysis.systems else "gameplay"
        manifest = self.engine.create_manifest(analysis.feature_name, category)
        gt = self.ground_truth.scan_manifest(manifest)
        missing = [a.name for a in manifest.get_missing()]

        self.activity.log(
            f"Manifest created: {manifest.total_count} assets, {len(missing)} missing",
            ActivityType.INFO,
            feature_name=analysis.feature_name,
        )

        production_result = None
        status = "ANALYZED"

        if generate and missing:
            self.activity.log("Generating missing assets...", ActivityType.GENERATING, feature_name=analysis.feature_name)
            result = self.engine.generate_missing_assets(manifest)
            production_result = result.model_dump(mode="json")
            status = result.status
            gt = self.ground_truth.scan_manifest(manifest)

        verified_pct = gt.verified_progress_pct

        report_lines = [
            f"Feature: {analysis.feature_name}",
            f"Systems: {', '.join(analysis.systems)}",
            f"Required assets: {manifest.total_count}",
            f"Missing: {len(missing)}",
            f"Verified: {verified_pct:.1f}%",
            "Status: NOT PRODUCTION READY" if verified_pct < 100 else "Status: VERIFIED",
        ]

        return NLGameCreatorResult(
            status=status,
            analysis=analysis,
            manifest_summary=manifest.summary(),
            missing_assets=missing,
            production_result=production_result,
            verified_pct=verified_pct,
            report="\n".join(report_lines),
        )

    def _derive_feature_name(self, request: str) -> str:
        """Extract a feature name from natural language."""
        # Strip common prefixes
        text = re.sub(r"^(create|make|build|add|generate)\s+(a|an|the)?\s*", "", request.strip(), flags=re.I)
        # Take first clause
        text = re.split(r"[.,;]", text)[0].strip()
        # Title case, max 4 words
        words = text.split()[:6]
        name = " ".join(words).title()
        return name or "New Feature"
