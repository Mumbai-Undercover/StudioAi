"""Krea AI adapter — DEFERRED. Production routes to Alpha3D via registry aliases."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from packages.core.production_mode import block_result, is_production_mode
from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter

STAGING_DIR = Path(".studioai/staging/krea")
API_BASE = "https://api.krea.ai"
DEFAULT_MODEL = "bfl/flux-1-dev"
POLL_INTERVAL_SEC = 2.0
MAX_POLL_SEC = 90.0


class KreaAdapter(BaseProductionAdapter):
    provider_name = "krea"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        self._api_key = os.environ.get("KREA_API_KEY", "")

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        prompt = spec.get("prompt", asset_name)
        asset_type = (spec.get("asset_type") or "").upper()

        if asset_type in ("STATIC_MESH", "SKELETAL_MESH", "GLB", "FBX", "OBJ"):
            return self._create_mesh_via_tripo(asset_name, prompt, spec)

        if not self._api_key:
            if is_production_mode():
                return block_result(
                    self.provider_name,
                    asset_name,
                    "Krea API unavailable — set KREA_API_KEY or switch STUDIOAI_MODE=mock",
                )
            return self._create_simulated(asset_name, prompt)

        try:
            out_path = self._generate_image(asset_name, prompt, spec)
            return AdapterResult(
                success=True,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                output_path=str(out_path),
                message=f"Krea image generated for '{asset_name}'",
                metadata={"prompt": prompt, "model": DEFAULT_MODEL},
            )
        except Exception as exc:
            return AdapterResult(
                success=False,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                error=str(exc),
                message=f"KREA FAILED: {exc}",
                metadata={"blocked": True},
            )

    def _create_mesh_via_tripo(self, asset_name: str, prompt: str, spec: dict[str, Any]) -> AdapterResult:
        """Krea is 2D-only — route mesh requests to Tripo when configured."""
        if not os.environ.get("TRIPO_API_KEY"):
            return block_result(
                self.provider_name,
                asset_name,
                "3D mesh requires Tripo — set TRIPO_API_KEY (Krea generates 2D textures only)",
            )
        from packages.integrations.adapters.tripo_adapter import TripoAdapter

        return TripoAdapter().create(asset_name, spec)

    def _generate_image(self, asset_name: str, prompt: str, spec: dict[str, Any]) -> Path:
        width = int(spec.get("width", 1024))
        height = int(spec.get("height", 1024))
        payload = {"prompt": prompt, "width": width, "height": height, "steps": 28}
        job = self._request("POST", f"/generate/image/{DEFAULT_MODEL}", payload)
        job_id = job.get("job_id") or job.get("id")
        if not job_id:
            raise RuntimeError(f"Krea did not return job_id: {job}")

        deadline = time.time() + MAX_POLL_SEC
        while time.time() < deadline:
            status = self._request("GET", f"/jobs/{job_id}")
            state = status.get("status", "")
            if state == "completed":
                urls = (status.get("result") or {}).get("urls") or []
                if not urls:
                    raise RuntimeError("Krea job completed but returned no image URLs")
                return self._download(urls[0], asset_name)
            if state in ("failed", "cancelled"):
                err = (status.get("result") or {}).get("error") or state
                raise RuntimeError(f"Krea job {state}: {err}")
            time.sleep(POLL_INTERVAL_SEC)
        raise TimeoutError(f"Krea job {job_id} timed out after {MAX_POLL_SEC}s")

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
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Krea HTTP {exc.code}: {body[:300]}") from exc

    def _download(self, url: str, asset_name: str) -> Path:
        ext = ".png"
        if ".jpg" in url or ".jpeg" in url:
            ext = ".jpg"
        out = STAGING_DIR / f"{asset_name}{ext}"
        with urllib.request.urlopen(url, timeout=120) as resp:
            out.write_bytes(resp.read())
        return out

    def _create_simulated(self, asset_name: str, prompt: str) -> AdapterResult:
        out = STAGING_DIR / f"{asset_name}.png"
        out.write_text(f"# Simulated Krea PNG for {asset_name}\n", encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Simulated Krea generation for '{asset_name}' (MOCK MODE)",
            metadata={"job_id": f"krea_{asset_name}", "simulated": True, "prompt": prompt},
        )

    def status(self, job_id: str) -> AdapterResult:
        if not self._api_key:
            return AdapterResult(
                success=False,
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message="KREA API key not configured",
            )
        try:
            data = self._request("GET", f"/jobs/{job_id}")
            return AdapterResult(
                success=data.get("status") == "completed",
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message=data.get("status", "unknown"),
                metadata=data,
            )
        except Exception as exc:
            return AdapterResult(
                success=False,
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message=str(exc),
            )

    def export(self, asset_name: str, output_format: str = "png", **kwargs: Any) -> AdapterResult:
        for ext in (".png", ".jpg", ".jpeg"):
            src = STAGING_DIR / f"{asset_name}{ext}"
            if src.exists():
                dest = STAGING_DIR / f"{asset_name}.{output_format}"
                dest.write_bytes(src.read_bytes())
                return AdapterResult(
                    success=True,
                    action=AdapterAction.EXPORT,
                    provider=self.provider_name,
                    asset_name=asset_name,
                    output_path=str(dest),
                )
        return AdapterResult(
            success=False,
            action=AdapterAction.EXPORT,
            provider=self.provider_name,
            asset_name=asset_name,
            error=f"Asset not found in staging: {asset_name}",
        )

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        path = Path(file_path)
        if not path.exists() or path.stat().st_size < 64:
            return AdapterResult(
                success=False,
                action=AdapterAction.VALIDATE,
                provider=self.provider_name,
                error=f"File not found or too small: {file_path}",
            )
        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return AdapterResult(
                success=True,
                action=AdapterAction.VALIDATE,
                provider=self.provider_name,
                message="Krea image validated",
                metadata={"valid": True},
            )
        return AdapterResult(
            success=True,
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="File present",
            metadata={"valid": True},
        )
