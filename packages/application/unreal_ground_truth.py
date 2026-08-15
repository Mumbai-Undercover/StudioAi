"""
Unreal Ground Truth Scanner.

Compares StudioAI planned state against actual Unreal project contents.
Does NOT report 100% unless assets are verified in the UE Content folder.
"""

from __future__ import annotations

import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from loguru import logger
from pydantic import BaseModel, Field

from packages.domain.asset_manifest import AssetAvailability, FeatureManifest, ManifestAsset
from packages.domain.asset_state import AssetStage


class GroundTruthReport(BaseModel):
    """Comparison of planned vs actual Unreal state."""

    feature_name: str
    total_assets: int = 0
    verified_in_unreal: int = 0
    missing_in_unreal: int = 0
    source_only: int = 0
    verified_progress_pct: float = 0.0
    is_production_ready: bool = False
    asset_details: list[dict[str, Any]] = Field(default_factory=list)
    discrepancies: list[str] = Field(default_factory=list)


class UnrealGroundTruthScanner:
    """
    Scans the Unreal project Content folder and compares against manifests.

    Unreal is the final authority — StudioAI planned state is NOT trusted
    unless verified on disk.
    """

    UNREAL_ASSET_EXTENSIONS = {".uasset", ".umap"}
    _CONTENT_INDEX_TTL = 45.0
    _content_index_cache: dict[str, tuple[float, dict[str, list[Path]], list[dict[str, str]]]] = {}

    def __init__(self, game_root: Path | str | None = None) -> None:
        self.game_root = Path(game_root) if game_root else Path(r"L:\MumbaiUndercover\MumbaiUndercover")
        self.content_dir = self.game_root / "Content"
        self._staging_index: dict[str, list[Path]] | None = None

    def _build_content_index(self) -> tuple[dict[str, list[Path]], list[dict[str, str]]]:
        """Single walk of Content/ — reused for all manifest lookups.

        The returned `assets` list is capped at 2000 entries for memory reasons,
        BUT .umap files are ALWAYS included first so Maps verification never
        shows MISSING due to the cap.
        """
        cache_key = str(self.content_dir.resolve())
        now = time.time()
        cached = self._content_index_cache.get(cache_key)
        if cached and now - cached[0] < self._CONTENT_INDEX_TTL:
            return cached[1], cached[2]

        by_name: dict[str, list[Path]] = defaultdict(list)
        maps_assets: list[dict[str, str]] = []   # .umap — always included
        other_assets: list[dict[str, str]] = []   # .uasset — capped
        _MAX_OTHER = 2000

        if self.content_dir.exists():
            for ext in self.UNREAL_ASSET_EXTENSIONS:
                for p in self.content_dir.rglob(f"*{ext}"):
                    by_name[p.stem.lower()].append(p)
                    rel = p.relative_to(self.content_dir)
                    entry = {"name": p.stem, "path": str(rel), "type": ext}
                    if ext == ".umap":
                        maps_assets.append(entry)
                    elif len(other_assets) < _MAX_OTHER:
                        other_assets.append(entry)

        # Maps first so they are never truncated; other assets fill the rest
        assets = maps_assets + other_assets
        total_count = sum(len(v) for v in by_name.values())

        self._content_index_cache[cache_key] = (now, by_name, assets)
        return by_name, assets

    def _staging_lookup(self, asset_name: str) -> list[Path]:
        staging = Path(".studioai/staging")
        if not staging.exists():
            return []
        if self._staging_index is None:
            idx: dict[str, list[Path]] = defaultdict(list)
            for p in staging.rglob("*"):
                if p.is_file():
                    idx[p.stem.lower()].append(p)
            self._staging_index = idx
        return self._staging_index.get(asset_name.lower(), [])

    def invalidate_cache(self) -> None:
        """Clear cached Content tree (after imports or editor sync)."""
        cache_key = str(self.content_dir.resolve())
        self._content_index_cache.pop(cache_key, None)
        self._staging_index = None

    def _find_uasset(self, asset_name: str) -> list[Path]:
        """Search indexed Content folder for a .uasset or .umap by name."""
        by_name, _ = self._build_content_index()
        return by_name.get(asset_name.lower(), [])

    def _content_path_to_file(self, content_path: str) -> Path | None:
        """Convert /Game/Police/BP_Officer to filesystem path."""
        if not content_path.startswith("/Game/"):
            return None
        rel = content_path.replace("/Game/", "").replace(".", "/")
        candidate = self.content_dir / rel
        for ext in self.UNREAL_ASSET_EXTENSIONS:
            uasset = candidate.parent / f"{candidate.name}{ext}"
            if uasset.exists():
                return uasset
        return None

    def verify_asset(self, asset: ManifestAsset) -> dict[str, Any]:
        """Verify a single manifest asset against Unreal ground truth."""
        detail: dict[str, Any] = {
            "name": asset.name,
            "type": asset.asset_type.value,
            "planned_stage": asset.stage.value,
            "unreal_verified": False,
            "found_paths": [],
            "status": AssetAvailability.MISSING.value,
        }

        if asset.output_category.value == "SOURCE":
            found = self._staging_lookup(asset.name)
            detail["found_paths"] = [str(p) for p in found]
            detail["unreal_verified"] = False
            detail["source_available"] = bool(found)
            detail["status"] = AssetAvailability.AVAILABLE.value if found else AssetAvailability.MISSING.value
            return detail

        if asset.output_category.value == "DESIGN":
            detail["status"] = AssetAvailability.AVAILABLE.value if asset.metadata else AssetAvailability.REQUIRED.value
            return detail

        # Unreal content — search by name and content path
        found_by_name = self._find_uasset(asset.name)
        found_by_path = []
        if asset.content_path:
            p = self._content_path_to_file(asset.content_path)
            if p:
                found_by_path.append(p)

        all_found = found_by_name + found_by_path
        detail["found_paths"] = [str(p) for p in all_found]
        detail["unreal_verified"] = bool(all_found)

        if all_found:
            detail["status"] = AssetAvailability.VERIFIED.value
        elif asset.stage.value in ("GENERATED", "VALIDATED", "PROCESSED"):
            detail["status"] = AssetAvailability.AVAILABLE.value
            detail["discrepancy"] = f"{asset.name}: generated in StudioAI but NOT imported to Unreal"
        else:
            detail["status"] = AssetAvailability.MISSING.value

        return detail

    def scan_manifest(self, manifest: FeatureManifest) -> GroundTruthReport:
        """Full ground truth scan for a feature manifest."""
        details: list[dict[str, Any]] = []
        discrepancies: list[str] = []
        verified = 0
        missing = 0
        source_only = 0

        for asset in manifest.assets:
            detail = self.verify_asset(asset)
            details.append(detail)

            if detail["unreal_verified"]:
                verified += 1
                asset.availability = AssetAvailability.VERIFIED
                asset.unreal_verified = True
                asset.stage = AssetStage.VERIFIED
            elif detail.get("source_available"):
                source_only += 1
                asset.availability = AssetAvailability.AVAILABLE
            elif detail["status"] == AssetAvailability.AVAILABLE.value:
                source_only += 1
                asset.availability = AssetAvailability.AVAILABLE
            else:
                missing += 1
                asset.availability = AssetAvailability.MISSING
                if "discrepancy" in detail:
                    discrepancies.append(detail["discrepancy"])

        total = len(manifest.assets)
        progress = round(verified / total * 100, 1) if total else 0.0

        logger.info(
            f"GroundTruth [{manifest.feature_name}]: "
            f"{verified}/{total} verified, {missing} missing, {source_only} source-only"
        )

        return GroundTruthReport(
            feature_name=manifest.feature_name,
            total_assets=total,
            verified_in_unreal=verified,
            missing_in_unreal=missing,
            source_only=source_only,
            verified_progress_pct=progress,
            is_production_ready=verified == total and total > 0,
            asset_details=details,
            discrepancies=discrepancies,
        )

    def scan_content_tree(self) -> dict[str, Any]:
        """Inventory the Unreal Content folder (uses cached index)."""
        if not self.content_dir.exists():
            return {"exists": False, "path": str(self.content_dir), "assets": [], "total_assets": 0, "map_count": 0}

        by_name, assets = self._build_content_index()
        # Total is derived from by_name which is uncapped
        total = sum(len(v) for v in by_name.values())
        map_count = sum(
            1 for paths in by_name.values()
            for p in paths if p.suffix == ".umap"
        )
        return {
            "exists": True,
            "path": str(self.content_dir),
            "total_assets": total,
            "map_count": map_count,
            "assets": assets,
        }
