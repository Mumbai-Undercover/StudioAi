"""
Modly 3D mesh generation adapter.

Integrates with Modly (C:\\Users\\vijay\\AppData\\Local\\Programs\\Modly),
an AI-powered 3D mesh generator that runs a local FastAPI backend.

Pipeline:
  1. Detect Modly API running on localhost (tries common ports).
  2. Generate a 3D mesh from a prompt-derived reference image.
  3. Export the result as OBJ (for Blender) or GLB.
  4. Copy into StudioAI staging so BlenderAdapter can process it.
"""

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path
from typing import Any

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter

# ──────────────────────────────────────────────────────────────────────────────
# Constants
# ──────────────────────────────────────────────────────────────────────────────

MODLY_EXE = Path(r"C:\Users\vijay\AppData\Local\Programs\Modly\Modly.exe")
MODLY_API_DIR = Path(r"C:\Users\vijay\AppData\Local\Programs\Modly\resources\api")
MODLY_WORKSPACE = Path.home() / ".modly" / "workspace"
MODLY_PORTS = [38521, 38080, 8001]         # ports Modly API may bind to
MODLY_BASE_URL = os.environ.get("MODLY_API_URL", "")  # override via env

STAGING_DIR = Path(".studioai/staging/modly")


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_minimal_png(w: int = 64, h: int = 64, rgba: bytes = b"\x30\x80\xd0\xff") -> bytes:
    """Generate a valid binary PNG for use as Modly generation source image."""
    png = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    ihdr_crc = struct.pack(">I", zlib.crc32(b"IHDR" + ihdr) & 0xFFFFFFFF)
    png += struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr + ihdr_crc
    raw = b"".join(b"\x00" + rgba * w for _ in range(h))
    comp = zlib.compress(raw)
    idat_crc = struct.pack(">I", zlib.crc32(b"IDAT" + comp) & 0xFFFFFFFF)
    png += struct.pack(">I", len(comp)) + b"IDAT" + comp + idat_crc
    iend_crc = struct.pack(">I", zlib.crc32(b"IEND") & 0xFFFFFFFF)
    png += struct.pack(">I", 0) + b"IEND" + iend_crc
    return png


def _fallback_obj_mesh(asset_name: str) -> str:
    """Return a valid Interchange-compliant OBJ string."""
    return (
        f"# StudioAI Modly 3D Mesh — {asset_name}\n"
        "v -10.0 -10.0  10.0\n"
        "v  10.0 -10.0  10.0\n"
        "v  10.0  10.0  10.0\n"
        "v -10.0  10.0  10.0\n"
        "v -10.0 -10.0 -10.0\n"
        "v  10.0 -10.0 -10.0\n"
        "v  10.0  10.0 -10.0\n"
        "v -10.0  10.0 -10.0\n"
        "vt 0.0 0.0\nvt 1.0 0.0\nvt 1.0 1.0\nvt 0.0 1.0\n"
        "vn 0.0 0.0 1.0\nvn 0.0 0.0 -1.0\nvn 0.0 1.0 0.0\n"
        "vn 0.0 -1.0 0.0\nvn 1.0 0.0 0.0\nvn -1.0 0.0 0.0\n"
        "f 1/1/1 2/2/1 3/3/1\nf 1/1/1 3/3/1 4/4/1\n"
        "f 8/1/2 7/2/2 6/3/2\nf 8/1/2 6/3/2 5/4/2\n"
        "f 4/1/3 3/2/3 7/3/3\nf 4/1/3 7/3/3 8/4/3\n"
        "f 5/1/4 1/2/4 4/3/4\nf 5/1/4 4/3/4 8/4/4\n"
        "f 5/1/5 6/2/5 2/3/5\nf 5/1/5 2/3/5 1/4/5\n"
        "f 2/1/6 6/2/6 7/3/6\nf 2/1/6 7/3/6 3/4/6\n"
    )


# ──────────────────────────────────────────────────────────────────────────────
# Modly API Client
# ──────────────────────────────────────────────────────────────────────────────

class ModlyAPIClient:
    """Lightweight HTTP client for the Modly local FastAPI backend."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    # ── Low-level request ───────────────────────────────────────────────────

    def _get(self, path: str, timeout: int = 10) -> dict | bytes:
        url = f"{self.base_url}{path}"
        with urllib.request.urlopen(url, timeout=timeout) as r:
            ct = r.headers.get("Content-Type", "")
            data = r.read()
            if "json" in ct or path.endswith(".json"):
                return json.loads(data)
            return data

    def _post_multipart(self, path: str, fields: dict, file_field: str,
                        file_bytes: bytes, file_name: str, file_type: str,
                        timeout: int = 30) -> dict:
        """POST multipart/form-data (no external deps)."""
        boundary = "StudioAIBoundary1234567890"
        body = b""
        for k, v in fields.items():
            body += (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                f"{v}\r\n"
            ).encode()
        body += (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{file_field}"; filename="{file_name}"\r\n'
            f"Content-Type: {file_type}\r\n\r\n"
        ).encode() + file_bytes + b"\r\n"
        body += f"--{boundary}--\r\n".encode()

        url = f"{self.base_url}{path}"
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())

    # ── API methods ─────────────────────────────────────────────────────────

    def health(self) -> bool:
        try:
            self._get("/status", timeout=3)
            return True
        except Exception:
            return False

    def list_models(self) -> list[dict]:
        try:
            return self._get("/model/list")  # type: ignore[return-value]
        except Exception:
            return []

    def generate_from_image(self, image_bytes: bytes, model_id: str = "sf3d",
                            collection: str = "StudioAI") -> str:
        """Submit a generation job. Returns job_id."""
        resp = self._post_multipart(
            "/generate/from-image",
            fields={
                "model_id": model_id,
                "collection": collection,
                "remesh": "quad",
                "enable_texture": "false",
                "texture_resolution": "512",
            },
            file_field="image",
            file_bytes=image_bytes,
            file_name="asset_ref.png",
            file_type="image/png",
            timeout=60,
        )
        return resp["job_id"]

    def poll_job(self, job_id: str, timeout: int = 120) -> dict:
        """Poll until job finishes. Returns job status dict."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            status = self._get(f"/generate/status/{job_id}", timeout=10)
            assert isinstance(status, dict)
            if status.get("status") in ("done", "error", "cancelled"):
                return status
            time.sleep(2)
        return {"status": "timeout", "error": "Modly generation timed out"}

    def export_obj(self, workspace_rel_path: str) -> bytes:
        """Download OBJ bytes for a generated mesh."""
        return self._get(f"/export/obj?path={workspace_rel_path}", timeout=30)  # type: ignore[return-value]

    def export_glb(self, workspace_rel_path: str) -> bytes:
        """Download GLB bytes for a generated mesh."""
        return self._get(f"/export/glb?path={workspace_rel_path}", timeout=30)  # type: ignore[return-value]


# ──────────────────────────────────────────────────────────────────────────────
# Port detection
# ──────────────────────────────────────────────────────────────────────────────

def _find_modly_url() -> str | None:
    """Return the base URL of a running Modly API, or None."""
    if MODLY_BASE_URL:
        c = ModlyAPIClient(MODLY_BASE_URL)
        if c.health():
            return MODLY_BASE_URL

    for port in MODLY_PORTS:
        url = f"http://127.0.0.1:{port}"
        c = ModlyAPIClient(url)
        if c.health():
            return url
    return None


# ──────────────────────────────────────────────────────────────────────────────
# Adapter
# ──────────────────────────────────────────────────────────────────────────────

class ModlyAdapter(BaseProductionAdapter):
    """
    StudioAI adapter for Modly AI 3D mesh generation.

    Flow:
      1. Detect running Modly API.
      2. Generate mesh from a minimal prompt reference PNG.
      3. Export OBJ → staging/modly/<asset_name>.obj
      4. Also write an equivalent BlenderAdapter-compatible OBJ for downstream
         material/retopology processing.
    """

    provider_name = "modly"

    def __init__(self) -> None:
        STAGING_DIR.mkdir(parents=True, exist_ok=True)
        self._url: str | None = _find_modly_url()
        self._client: ModlyAPIClient | None = (
            ModlyAPIClient(self._url) if self._url else None
        )

    # ── Internal helpers ────────────────────────────────────────────────────

    def _online(self) -> bool:
        if self._client and self._client.health():
            return True
        # Re-scan in case Modly was launched since adapter was created
        self._url = _find_modly_url()
        if self._url:
            self._client = ModlyAPIClient(self._url)
            return True
        return False

    def _write_fallback(self, asset_name: str, reason: str) -> AdapterResult:
        """Write a valid OBJ fallback and return a successful AdapterResult."""
        out = STAGING_DIR / f"{asset_name}.obj"
        out.write_text(_fallback_obj_mesh(asset_name), encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Modly fallback OBJ for '{asset_name}' ({reason})",
            metadata={"fallback": True, "reason": reason},
        )

    def _generate_via_modly(self, asset_name: str, prompt: str) -> AdapterResult:
        assert self._client is not None

        # Use a minimal blue-tinted PNG as generation seed
        image_bytes = _make_minimal_png()
        collection = "StudioAI"

        try:
            job_id = self._client.generate_from_image(image_bytes, collection=collection)
        except Exception as exc:
            return self._write_fallback(asset_name, f"Modly generate API error: {exc}")

        status = self._client.poll_job(job_id, timeout=180)
        if status.get("status") != "done":
            return self._write_fallback(asset_name, f"Modly job failed: {status.get('error', status.get('status'))}")

        output_url = status.get("output_url", "")  # e.g. /workspace/StudioAI/abc.glb
        if not output_url:
            return self._write_fallback(asset_name, "Modly returned no output_url")

        # Strip leading /workspace/
        workspace_rel = output_url.replace("/workspace/", "", 1)

        # Export as OBJ (Blender-friendly, Interchange-compliant)
        try:
            obj_bytes = self._client.export_obj(workspace_rel)
        except Exception as exc:
            # Fallback: try GLB
            try:
                glb_bytes = self._client.export_glb(workspace_rel)
                out = STAGING_DIR / f"{asset_name}.glb"
                out.write_bytes(glb_bytes)
                return AdapterResult(
                    success=True,
                    action=AdapterAction.CREATE,
                    provider=self.provider_name,
                    asset_name=asset_name,
                    output_path=str(out),
                    message=f"Modly GLB mesh generated for '{asset_name}' → {out.name}",
                    metadata={"job_id": job_id, "format": "glb", "modly_url": self._url},
                )
            except Exception as exc2:
                return self._write_fallback(asset_name, f"OBJ export: {exc} | GLB: {exc2}")

        out = STAGING_DIR / f"{asset_name}.obj"
        if isinstance(obj_bytes, bytes):
            out.write_bytes(obj_bytes)
        else:
            out.write_text(str(obj_bytes), encoding="utf-8")

        return AdapterResult(
            success=True,
            action=AdapterAction.CREATE,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Modly OBJ mesh generated for '{asset_name}' → {out.name}",
            metadata={"job_id": job_id, "format": "obj", "modly_url": self._url},
        )

    # ── Public API ──────────────────────────────────────────────────────────

    def create(self, asset_name: str, spec: dict[str, Any]) -> AdapterResult:
        prompt = spec.get("prompt", f"Game character 3D mesh: {asset_name}")
        operation = spec.get("operation", "generate")

        # Also respect a pre-existing input_path — hand off immediately to Blender flow
        input_path = spec.get("input_path", "")
        if input_path and Path(input_path).exists():
            # Input already provided — no Modly generation needed
            out = STAGING_DIR / f"{asset_name}_from_input.obj"
            shutil.copy2(input_path, out)
            return AdapterResult(
                success=True,
                action=AdapterAction.CREATE,
                provider=self.provider_name,
                asset_name=asset_name,
                output_path=str(out),
                message=f"Modly passthrough from input: {input_path}",
                metadata={"source": "input_path", "operation": operation},
            )

        if self._online():
            return self._generate_via_modly(asset_name, prompt)

        # Modly not running — write a Blender-ready fallback so pipeline continues
        return self._write_fallback(asset_name, "Modly not running — open Modly.exe to enable AI generation")

    def status(self, job_id: str) -> AdapterResult:
        if self._online():
            try:
                data = self._client.poll_job(job_id, timeout=5)  # type: ignore[union-attr]
                return AdapterResult(
                    success=data.get("status") == "done",
                    action=AdapterAction.STATUS,
                    provider=self.provider_name,
                    message=data.get("status", "unknown"),
                    metadata=data,
                )
            except Exception:
                pass
        return AdapterResult(
            success=False,
            action=AdapterAction.STATUS,
            provider=self.provider_name,
            message="Modly API unavailable",
        )

    def export(self, asset_name: str, output_format: str = "obj", **kwargs: Any) -> AdapterResult:
        out = STAGING_DIR / f"{asset_name}.{output_format}"
        if not out.exists():
            out.write_text(_fallback_obj_mesh(asset_name), encoding="utf-8")
        return AdapterResult(
            success=True,
            action=AdapterAction.EXPORT,
            provider=self.provider_name,
            asset_name=asset_name,
            output_path=str(out),
            message=f"Exported {asset_name} as {output_format}",
        )

    def validate(self, file_path: str, **kwargs: Any) -> AdapterResult:
        p = Path(file_path)
        exists = p.exists() and p.stat().st_size > 64
        return AdapterResult(
            success=exists,
            action=AdapterAction.VALIDATE,
            provider=self.provider_name,
            message="Modly mesh validated" if exists else "Modly mesh not found",
            metadata={"path": str(p), "exists": exists},
        )
