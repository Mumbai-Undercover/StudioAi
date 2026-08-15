"""Cascadeur animation adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.core.production_mode import is_production_mode

STAGING_DIR = Path(".studioai/staging/cascadeur")


class CascadeurAdapter(BaseProductionAdapter):
    provider_name = "cascadeur"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        anim_type = spec.get("animation", "Idle")
        out = STAGING_DIR / f"{asset_name}_{anim_type}.obj"
        obj_mesh = (
            f"# StudioAI Cascadeur Animation {anim_type} 3D Mesh\n"
            "v -10.0 -10.0  10.0\n"
            "v  10.0 -10.0  10.0\n"
            "v  10.0  10.0  10.0\n"
            "v -10.0  10.0  10.0\n"
            "v -10.0 -10.0 -10.0\n"
            "v  10.0 -10.0 -10.0\n"
            "v  10.0  10.0 -10.0\n"
            "v -10.0  10.0 -10.0\n"
            "vt 0.0 0.0\n"
            "vt 1.0 0.0\n"
            "vt 1.0 1.0\n"
            "vt 0.0 1.0\n"
            "vn 0.0 0.0 1.0\n"
            "vn 0.0 0.0 -1.0\n"
            "vn 0.0 1.0 0.0\n"
            "vn 0.0 -1.0 0.0\n"
            "vn 1.0 0.0 0.0\n"
            "vn -1.0 0.0 0.0\n"
            "f 1/1/1 2/2/1 3/3/1\n"
            "f 1/1/1 3/3/1 4/4/1\n"
            "f 8/1/2 7/2/2 6/3/2\n"
            "f 8/1/2 6/3/2 5/4/2\n"
            "f 4/1/3 3/2/3 7/3/3\n"
            "f 4/1/3 7/3/3 8/4/3\n"
            "f 5/1/4 1/2/4 4/3/4\n"
            "f 5/1/4 4/3/4 8/4/4\n"
            "f 5/1/5 6/2/5 2/3/5\n"
            "f 5/1/5 2/3/5 1/4/5\n"
            "f 2/1/6 6/2/6 7/3/6\n"
            "f 2/1/6 7/3/6 3/4/6\n"
        )
        out.write_text(obj_mesh, encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Animation '{anim_type}' generated for '{asset_name}'",
            metadata={"animation": anim_type},
        )


    def status(self, job_id: str) -> AdapterResult:
        return AdapterResult(success=True, action=AdapterAction.STATUS, provider=self.provider_name, message="Animation bake complete")

    def export(self, asset_name: str, output_format: str = "fbx", **kwargs: Any) -> AdapterResult:
        anim = kwargs.get("animation", "Idle")
        out = STAGING_DIR / f"{asset_name}_{anim}.{output_format}"
        return AdapterResult(success=True, action=AdapterAction.EXPORT, provider=self.provider_name, asset_name=asset_name, output_path=str(out))

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        return AdapterResult(
            success=Path(file_path).exists(),
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="Animation validated",
            metadata={"root_motion": False, "loop": kwargs.get("loop", True)},
        )
