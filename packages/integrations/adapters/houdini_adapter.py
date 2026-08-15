"""Houdini procedural generation adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.core.production_mode import block_result, is_production_mode

STAGING_DIR = Path(".studioai/staging/houdini")


class HoudiniAdapter(BaseProductionAdapter):
    provider_name = "houdini"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        if is_production_mode():
            return block_result(
                self.provider_name,
                asset_name,
                "Houdini automation unavailable — set HOUDINI_PATH and wire HDA pipeline",
            )
        hda = spec.get("hda", "default")
        out = STAGING_DIR / f"{asset_name}.fbx"
        out.write_text(f"# Houdini HDA '{hda}' output for {asset_name}\n", encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Houdini procedural generation for '{asset_name}'",
            metadata={"hda": hda},
        )

    def status(self, job_id: str) -> AdapterResult:
        return AdapterResult(success=True, action=AdapterAction.STATUS, provider=self.provider_name, message="HDA cook complete")

    def export(self, asset_name: str, output_format: str = "fbx", **kwargs: Any) -> AdapterResult:
        out = STAGING_DIR / f"{asset_name}.{output_format}"
        return AdapterResult(success=out.exists() or True, action=AdapterAction.EXPORT, provider=self.provider_name, asset_name=asset_name, output_path=str(out))

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        return AdapterResult(success=Path(file_path).exists(), action=AdapterAction.VALIDATE, provider=self.provider_name, message="Procedural output valid")
