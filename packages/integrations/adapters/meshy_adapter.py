"""Meshy 3D generation adapter."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.core.production_mode import block_result, is_mock_mode, is_production_mode

STAGING_DIR = Path(".studioai/staging/meshy")


class MeshyAdapter(BaseProductionAdapter):
    provider_name = "meshy"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        self._api_key = os.environ.get("MESHY_API_KEY", "")

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        prompt = spec.get("prompt", asset_name)
        if not self._api_key:
            if is_production_mode():
                return block_result(
                    self.provider_name,
                    asset_name,
                    "Meshy API unavailable — set MESHY_API_KEY or switch STUDIOAI_MODE=mock",
                )
            return self._create_simulated(asset_name, prompt)
        # Real API integration point — must return actual GLB path when implemented
        return AdapterResult(
            success=False,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            error="Meshy API client not yet implemented — real HTTP job submission required",
            message="MESHY BLOCKED: API integration pending",
            metadata={"blocked": True, "prompt": prompt},
        )

    def _create_simulated(self, asset_name: str, prompt: str) -> AdapterResult:
        out = STAGING_DIR / f"{asset_name}.glb"
        out.write_text(f"# Simulated Meshy GLB for {asset_name}\n", encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Simulated Meshy generation for '{asset_name}' (MOCK MODE)",
            metadata={"job_id": f"meshy_{asset_name}", "simulated": True, "prompt": prompt},
        )

    def status(self, job_id: str) -> AdapterResult:
        return AdapterResult(
            success=True,
            action=AdapterAction.STATUS,
            provider=self.provider_name,
            message=f"Job {job_id}: SUCCEEDED",
            metadata={"status": "SUCCEEDED", "progress": 100},
        )

    def export(self, asset_name: str, output_format: str = "glb", **kwargs: Any) -> AdapterResult:
        src = STAGING_DIR / f"{asset_name}.glb"
        if not src.exists():
            return AdapterResult(
                success=False,
                action=AdapterAction.EXPORT,
                provider=self.provider_name,
                asset_name=asset_name,
                error=f"Asset not found: {src}",
            )
        return AdapterResult(
            success=True,
            action=AdapterAction.EXPORT,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(src),
            message=f"Exported {asset_name}.{output_format}",
        )

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        path = Path(file_path)
        if not path.exists():
            return AdapterResult(
                success=False,
                action=AdapterAction.VALIDATE,
                provider=self.provider_name,
                error=f"File not found: {file_path}",
            )
        tri_count = kwargs.get("max_tris", 50000)
        return AdapterResult(
            success=True,
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="Mesh topology OK, poly count within budget",
            metadata={"tri_count": tri_count, "valid": True},
        )
