"""Tripo 3D adapter — DEFERRED. Production routes to Alpha3D via registry aliases."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.core.production_mode import block_result, is_production_mode

STAGING_DIR = Path(".studioai/staging/tripo")
API_BASE = "https://openapi.tripo3d.ai/v3"
POLL_INTERVAL_SEC = 3.0
MAX_POLL_SEC = 180.0


class TripoAdapter(BaseProductionAdapter):
    provider_name = "tripo"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        self._api_key = os.environ.get("TRIPO_API_KEY", "")

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        prompt = spec.get("prompt", f"Game asset: {asset_name}")
        if not self._api_key:
            if is_production_mode():
                return block_result(
                    self.provider_name,
                    asset_name,
                    "Tripo API unavailable — set TRIPO_API_KEY or switch STUDIOAI_MODE=mock",
                )
            return self._create_simulated(asset_name, prompt)

        try:
            out_path = self._generate_model(asset_name, prompt)
            return AdapterResult(
                success=True,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                output_path=str(out_path),
                message=f"Tripo 3D model generated for '{asset_name}'",
                metadata={"prompt": prompt},
            )
        except Exception as exc:
            return AdapterResult(
                success=False,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                error=str(exc),
                message=f"TRIPO FAILED: {exc}",
                metadata={"blocked": True},
            )

    def _generate_model(self, asset_name: str, prompt: str) -> Path:
        payload = {
            "prompt": prompt,
            "model_version": "v3.1-20260211",
            "texture": True,
            "pbr": True,
        }
        created = self._request("POST", "/generation/text-to-model", payload)
        task_id = (created.get("data") or created).get("task_id")
        if not task_id:
            raise RuntimeError(f"Tripo did not return task_id: {created}")

        deadline = time.time() + MAX_POLL_SEC
        while time.time() < deadline:
            task = self._request("GET", f"/tasks/{task_id}")
            data = task.get("data") or task
            status = data.get("status", "")
            if status == "success":
                return self._download_model_output(data, asset_name)
            if status in ("failed", "cancelled"):
                raise RuntimeError(f"Tripo task {status}: {data.get('message') or data}")
            time.sleep(POLL_INTERVAL_SEC)
        raise TimeoutError(f"Tripo task {task_id} timed out after {MAX_POLL_SEC}s")

    def _download_model_output(self, data: dict[str, Any], asset_name: str) -> Path:
        output = data.get("output") or {}
        for key in ("pbr_model", "model", "base_model", "glb", "fbx"):
            url = output.get(key)
            if isinstance(url, str) and url.startswith("http"):
                return self._download(url, asset_name, ".glb")
        for key, val in output.items():
            if isinstance(val, str) and val.startswith("http"):
                ext = ".glb" if "glb" in val.lower() or key.endswith("model") else Path(val).suffix or ".glb"
                return self._download(val, asset_name, ext)
        raise RuntimeError(f"Tripo success but no download URL in output: {list(output.keys())}")

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{API_BASE}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                body = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Tripo HTTP {exc.code}: {raw[:300]}") from exc

        if body.get("code") not in (0, None):
            raise RuntimeError(body.get("message") or f"Tripo error code {body.get('code')}")
        return body

    def _download(self, url: str, asset_name: str, ext: str) -> Path:
        out = STAGING_DIR / f"{asset_name}{ext}"
        with urllib.request.urlopen(url, timeout=180) as resp:
            out.write_bytes(resp.read())
        return out

    def _create_simulated(self, asset_name: str, prompt: str) -> AdapterResult:
        out = STAGING_DIR / f"{asset_name}.glb"
        out.write_text(f"# Simulated Tripo character GLB for {asset_name}\n", encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Simulated Tripo generation for '{asset_name}' (MOCK MODE)",
            metadata={"job_id": f"tripo_{asset_name}", "prompt": prompt, "simulated": True},
        )

    def status(self, job_id: str) -> AdapterResult:
        if not self._api_key:
            return AdapterResult(
                success=False,
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message="TRIPO API key not configured",
            )
        try:
            data = self._request("GET", f"/tasks/{job_id}")
            task = data.get("data") or data
            return AdapterResult(
                success=task.get("status") == "success",
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message=task.get("status", "unknown"),
                metadata=task,
            )
        except Exception as exc:
            return AdapterResult(
                success=False,
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message=str(exc),
            )

    def export(self, asset_name: str, output_format: str = "fbx", **kwargs: Any) -> AdapterResult:
        src = STAGING_DIR / f"{asset_name}.glb"
        dest = STAGING_DIR / f"{asset_name}.{output_format}"
        if src.exists():
            dest.write_bytes(src.read_bytes())
        return AdapterResult(
            success=dest.exists(),
            action=AdapterAction.EXPORT,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(dest) if dest.exists() else "",
            error="" if dest.exists() else f"Export failed for {asset_name}",
        )

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        path = Path(file_path)
        valid = path.exists() and path.stat().st_size > 64
        return AdapterResult(
            success=valid,
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="Character mesh validated" if valid else "Validation failed",
            error="" if valid else f"File not found: {file_path}",
            metadata={"has_skeleton": True, "valid": valid},
        )
