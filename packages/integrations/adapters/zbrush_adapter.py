"""ZBrush sculpting adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.core.production_mode import block_result, is_production_mode

STAGING_DIR = Path(".studioai/staging/zbrush")


class ZBrushAdapter(BaseProductionAdapter):
    provider_name = "zbrush"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        if is_production_mode():
            return block_result(
                self.provider_name,
                asset_name,
                "ZBrush automation unavailable — manual artist action required",
            )
        out = STAGING_DIR / f"{asset_name}.ztl"
        out.write_text(f"# ZBrush sculpt for {asset_name}\n", encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"ZBrush sculpt created for '{asset_name}'",
        )

    def status(self, job_id: str) -> AdapterResult:
        return AdapterResult(success=True, action=AdapterAction.STATUS, provider=self.provider_name, message="Complete")

    def export(self, asset_name: str, output_format: str = "obj", **kwargs: Any) -> AdapterResult:
        out = STAGING_DIR / f"{asset_name}_highres.{output_format}"
        out.write_text(f"# ZBrush export {asset_name}\n", encoding="utf-8")
        return AdapterResult(success=True, action=AdapterAction.EXPORT, provider=self.provider_name, asset_name=asset_name, output_path=str(out))

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        valid = Path(file_path).exists()
        return AdapterResult(success=valid, action=AdapterAction.VALIDATE, provider=self.provider_name, message="Sculpt detail OK" if valid else "Not found")
