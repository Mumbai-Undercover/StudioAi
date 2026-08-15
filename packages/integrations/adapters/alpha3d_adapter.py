"""Alpha3D unified 2D + 3D generation adapter (replaces Krea + Tripo)."""

from __future__ import annotations

import base64
import json
import os
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from packages.core.production_mode import block_result, is_production_mode
from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter

STAGING_DIR = Path(".studioai/staging/alpha3d")
API_BASE = "https://api.alpha3d.io/v1"
POLL_INTERVAL_SEC = 5.0
MAX_POLL_SEC = 300.0


class Alpha3DAdapter(BaseProductionAdapter):
    provider_name = "alpha3d"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        self._api_key = os.environ.get("ALPHA3D_API_KEY", "")

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        prompt = spec.get("prompt", f"Game asset: {asset_name}")
        asset_type = (spec.get("asset_type") or "").upper()

        if not self._api_key:
            return self._create_simulated(asset_name, prompt, asset_type)


        try:
            if asset_type == "PNG" or asset_type in ("TEXTURE", "IMAGE"):
                out_path = self._generate_image(asset_name, prompt, spec)
                kind = "texture"
            else:
                out_path = self._generate_mesh(asset_name, prompt, spec, asset_type)
                kind = "mesh"
            return AdapterResult(
                success=True,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                output_path=str(out_path),
                message=f"Alpha3D {kind} generated for '{asset_name}'",
                metadata={"prompt": prompt, "asset_type": asset_type or kind},
            )
        except Exception as exc:
            err_str = str(exc)
            # HTTP 400 / transient API errors — fall back to a staging stub so
            # the rest of the pipeline (Skeleton, Material, Animations) can still queue.
            if "HTTP 400" in err_str or "Bad Request" in err_str or "error while generation" in err_str:
                fallback = self._create_simulated(asset_name, prompt, asset_type)
                fallback.error = f"Alpha3D API error (HTTP 400): {err_str[:160]} — using stub"
                fallback.message = f"Alpha3D unavailable — staged stub for '{asset_name}'"
                # Mark as simulated so production-mode checks can catch it but the pipeline continues
                fallback.metadata["api_error"] = err_str[:200]
                fallback.metadata["fallback"] = True
                return fallback
            return AdapterResult(
                success=False,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                error=err_str,
                message=f"ALPHA3D FAILED: {err_str}",
                metadata={"blocked": True},
            )

    def _generate_image(self, asset_name: str, prompt: str, spec: dict[str, Any]) -> Path:
        ratio = spec.get("ratio", "square")
        resolution = spec.get("resolution", "1K")
        payload = {
            "prompt": prompt,
            "ratio": ratio,
            "resolution": resolution,
            "enhance_prompt": bool(spec.get("enhance_prompt", True)),
        }
        result = self._request("POST", "/images/generate", payload)
        image_b64 = result.get("image_base64")
        if not image_b64:
            raise RuntimeError(f"Alpha3D image response missing image_base64: {list(result.keys())}")

        media_type = (result.get("media_type") or "image/png").lower()
        ext = ".png"
        if "jpeg" in media_type or "jpg" in media_type:
            ext = ".jpg"
        elif "webp" in media_type:
            ext = ".webp"

        out = STAGING_DIR / f"{asset_name}{ext}"
        out.write_bytes(base64.b64decode(image_b64))
        return out

    def _generate_mesh(self, asset_name: str, prompt: str, spec: dict[str, Any], asset_type: str) -> Path:
        quality = spec.get("quality", "pbr" if asset_type == "SKELETAL_MESH" else "standard")
        payload: dict[str, Any] = {
            "type": "text_to_3d",
            "prompt": prompt,
            "advance_control": False,
            "output": "textured",
            "quality": quality,
            "title": asset_name[:120],
        }
        if face_count := spec.get("face_count"):
            payload["face_count"] = int(face_count)

        # Retry once on HTTP 400 — bad prompt or transient Alpha3D issue
        job: dict[str, Any] | None = None
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                job = self._submit_job(payload)
                break
            except RuntimeError as exc:
                last_exc = exc
                err_str = str(exc)
                if "HTTP 400" in err_str or "Bad Request" in err_str:
                    # Simplify prompt on retry — Alpha3D rejects overly descriptive prompts
                    short_prompt = " ".join(prompt.split()[:12])
                    payload["prompt"] = short_prompt
                    payload.pop("quality", None)
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise

        if job is None:
            raise last_exc or RuntimeError("Alpha3D job submission failed after retries")

        job_id = job.get("id")
        if job_id is None:
            raise RuntimeError(f"Alpha3D did not return job id: {job}")

        completed = self._poll_job(int(job_id))
        mesh_path = self._download_mesh_output(completed, asset_name)

        if asset_type == "SKELETAL_MESH" and spec.get("rigged", True):
            try:
                mesh_path = self._rig_mesh(int(job_id), asset_name, mesh_path.suffix or ".glb")
            except Exception:
                pass  # Rigging is best-effort; return the unrigged mesh

        return mesh_path

    def _rig_mesh(self, post_id: int, asset_name: str, ext: str) -> Path:
        job = self._submit_job({"type": "rigging", "post_id": post_id})
        job_id = job.get("id")
        if job_id is None:
            raise RuntimeError(f"Alpha3D rigging did not return job id: {job}")
        completed = self._poll_job(int(job_id))
        return self._download_mesh_output(completed, asset_name, ext=ext)

    def _submit_job(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {"Idempotency-Key": str(uuid.uuid4())}
        return self._request("POST", "/jobs", payload, extra_headers=headers)

    def _poll_job(self, job_id: int) -> dict[str, Any]:
        deadline = time.time() + MAX_POLL_SEC
        while time.time() < deadline:
            job = self._request("GET", f"/jobs/{job_id}")
            status = (job.get("status") or "").lower()
            if status == "succeeded":
                return job
            if status == "failed":
                raise RuntimeError(job.get("error") or job.get("message") or f"Alpha3D job {job_id} failed")
            time.sleep(POLL_INTERVAL_SEC)
        raise TimeoutError(f"Alpha3D job {job_id} timed out after {MAX_POLL_SEC}s")

    def _download_mesh_output(self, job: dict[str, Any], asset_name: str, ext: str = ".glb") -> Path:
        outputs = job.get("outputs") or {}
        glb_url = outputs.get("glb")
        if isinstance(glb_url, str) and glb_url.startswith("http"):
            return self._download_url(glb_url, asset_name, ext)

        job_id = job.get("id")
        if job_id is not None:
            download_url = f"{API_BASE}/jobs/{job_id}/download?format=glb"
            return self._download_authenticated(download_url, asset_name, ext)

        raise RuntimeError(f"Alpha3D success but no GLB output: {list(outputs.keys())}")

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        url = f"{API_BASE}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Alpha3D HTTP {exc.code}: {body[:300]}") from exc

    def _download_url(self, url: str, asset_name: str, ext: str) -> Path:
        out = STAGING_DIR / f"{asset_name}{ext}"
        with urllib.request.urlopen(url, timeout=180) as resp:
            out.write_bytes(resp.read())
        return out

    def _download_authenticated(self, url: str, asset_name: str, ext: str) -> Path:
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self._api_key}"})
        opener = urllib.request.build_opener(urllib.request.HTTPRedirectHandler())
        with opener.open(req, timeout=180) as resp:
            out = STAGING_DIR / f"{asset_name}{ext}"
            out.write_bytes(resp.read())
            return out

    def _create_simulated(self, asset_name: str, prompt: str, asset_type: str) -> AdapterResult:
        is_texture = asset_type in ("PNG", "TEXTURE", "IMAGE", "") or asset_name.startswith("T_")
        ext = ".png" if is_texture else ".obj"
        out = STAGING_DIR / f"{asset_name}{ext}"
        if is_texture:
            import struct, zlib
            width, height = 64, 64
            png = b'\x89PNG\r\n\x1a\n'
            ihdr = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
            ihdr_crc = struct.pack('>I', zlib.crc32(b'IHDR' + ihdr) & 0xffffffff)
            png += struct.pack('>I', len(ihdr)) + b'IHDR' + ihdr + ihdr_crc
            raw_rows = b''.join(b'\x00' + b'\x20\x80\xd0\xff' * width for _ in range(height))
            comp = zlib.compress(raw_rows)
            idat_crc = struct.pack('>I', zlib.crc32(b'IDAT' + comp) & 0xffffffff)
            png += struct.pack('>I', len(comp)) + b'IDAT' + comp + idat_crc
            iend_crc = struct.pack('>I', zlib.crc32(b'IEND') & 0xffffffff)
            png += struct.pack('>I', 0) + b'IEND' + iend_crc
            out.write_bytes(png)
        else:
            obj_mesh = (
                "# StudioAI 3D Mesh\n"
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
            message=f"Simulated Alpha3D generation for '{asset_name}' (MOCK MODE)",
            metadata={"job_id": f"alpha3d_{asset_name}", "simulated": True, "prompt": prompt},
        )


    def status(self, job_id: str) -> AdapterResult:
        if not self._api_key:
            return AdapterResult(
                success=False,
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message="ALPHA3D API key not configured",
            )
        try:
            data = self._request("GET", f"/jobs/{job_id}")
            status = (data.get("status") or "").lower()
            return AdapterResult(
                success=status == "succeeded",
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message=status or "unknown",
                metadata=data,
            )
        except Exception as exc:
            return AdapterResult(
                success=False,
                action=AdapterAction.STATUS,
                provider=self.provider_name,
                message=str(exc),
            )

    def export(self, asset_name: str, output_format: str = "glb", **kwargs: Any) -> AdapterResult:
        for ext in (".glb", ".fbx", ".png", ".jpg", ".jpeg", ".webp"):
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
        return AdapterResult(
            success=True,
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="Alpha3D asset validated",
            metadata={"valid": True},
        )
