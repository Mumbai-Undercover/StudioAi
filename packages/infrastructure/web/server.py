"""
StudioAI FastAPI & WebSockets Server Endpoint.
"""

from typing import Any

from packages.application.capability_registry import CapabilityRegistry
from packages.core.state_manager import StateManager

try:
    from fastapi import FastAPI, WebSocket

    FASTAPI_INSTALLED = True
except ImportError:
    FASTAPI_INSTALLED = False

state_mgr = StateManager.get_instance()
capability_reg = CapabilityRegistry.get_instance()

if FASTAPI_INSTALLED:
    app = FastAPI(title="StudioAI Engineering Operating System API", version="1.0.0")

    from pathlib import Path

    from fastapi.staticfiles import StaticFiles

    dashboard_dir = Path(__file__).resolve().parents[3] / "apps" / "dashboard"

    @app.get("/api/v1/health")
    def get_health() -> dict[str, Any]:
        return {"status": "healthy", "service": "StudioAI OS", "version": "1.0.0"}

    @app.get("/api/v1/features")
    def get_features() -> dict[str, Any]:
        return {"features": state_mgr.state.active_features}

    @app.get("/api/v1/providers")
    def get_providers() -> list[dict[str, Any]]:
        return [p.model_dump() for p in capability_reg.list_profiles()]

    if dashboard_dir.exists():
        app.mount(
            "/dashboard", StaticFiles(directory=str(dashboard_dir), html=True), name="dashboard"
        )

    @app.websocket("/api/v1/ws")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        await websocket.send_json({"event": "connected", "state": state_mgr.get_state_summary()})
        await websocket.close()
else:
    app = None
