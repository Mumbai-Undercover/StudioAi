"""Ludus / C++ source code generation adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.infrastructure.tools.unreal_tool import UnrealTool

STAGING_DIR = Path(".studioai/staging/source")


class LudusAdapter(BaseProductionAdapter):
    """Generates C++ source scaffolding — SOURCE output, not a completed Unreal asset."""

    provider_name = "ludus"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        self._unreal = UnrealTool()

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        asset_type = spec.get("asset_type", "CPP_CLASS")
        class_name = asset_name.replace("Character", "").replace("Vehicle", "").replace("Component", "")

        if "Character" in asset_name:
            code = self._unreal.generate_character(class_name)
        elif "Quest" in asset_name or "Manager" in asset_name:
            code = self._unreal.generate_quest(class_name)
        elif "Controller" in asset_name or "AI" in asset_name:
            code = self._unreal.generate_npc(class_name)
        else:
            code = self._unreal.generate_character(class_name)

        header_path = STAGING_DIR / f"{asset_name}.h"
        cpp_path = STAGING_DIR / f"{asset_name}.cpp"
        header_path.write_text(code["header"], encoding="utf-8")
        cpp_path.write_text(code["cpp"], encoding="utf-8")

        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(header_path),
            message=f"C++ source scaffolded for '{asset_name}' (SOURCE only — not a Unreal asset)",
            metadata={
                "header": str(header_path),
                "cpp": str(cpp_path),
                "asset_type": asset_type,
                "note": "C++ must be compiled in Unreal to become usable",
            },
        )

    def status(self, job_id: str) -> AdapterResult:
        return AdapterResult(
            success=True,
            action=AdapterAction.STATUS,
            provider=self.provider_name,
            message="C++ scaffolding complete",
            metadata={"status": "SUCCEEDED"},
        )

    def export(self, asset_name: str, output_format: str = "h", **kwargs: Any) -> AdapterResult:
        path = STAGING_DIR / f"{asset_name}.{output_format}"
        return AdapterResult(
            success=path.exists(),
            action=AdapterAction.EXPORT,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(path) if path.exists() else "",
        )

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        valid = Path(file_path).exists()
        return AdapterResult(
            success=valid,
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="C++ source file exists" if valid else "Source file missing",
            metadata={"compiled_in_unreal": False, "valid": valid},
        )
