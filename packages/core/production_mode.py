"""
StudioAI execution mode — REAL PRODUCTION vs MOCK / DEVELOPMENT.

In production mode:
  - No fake GLB/FBX/ZTL files
  - No simulated Unreal build/test success
  - Queue-only Unreal work is IN_PRODUCTION, not CREATED
  - Unknown tool state → BLOCKED / UNKNOWN, never SUCCESS
"""

from __future__ import annotations

import os
from enum import StrEnum


class StudioAIMode(StrEnum):
    PRODUCTION = "production"
    MOCK = "mock"


def get_studio_mode() -> StudioAIMode:
    raw = os.environ.get("STUDIOAI_MODE", "production").strip().lower()
    if raw in ("mock", "development", "dev", "simulation", "simulated"):
        return StudioAIMode.MOCK
    return StudioAIMode.PRODUCTION


def is_production_mode() -> bool:
    return get_studio_mode() == StudioAIMode.PRODUCTION


def is_mock_mode() -> bool:
    return get_studio_mode() == StudioAIMode.MOCK


def require_real_output(provider: str, reason: str) -> None:
    """Raise in production mode when a provider cannot produce real output."""
    if is_production_mode():
        raise RuntimeError(f"{provider} OFFLINE — {reason}")


def block_result(provider: str, asset_name: str, reason: str):
    """Standard blocked adapter result for production mode."""
    from packages.integrations.adapters.base import AdapterAction, AdapterResult

    return AdapterResult(
        success=False,
        action=AdapterAction.CREATE,
        provider=provider,
        asset_name=asset_name,
        error=reason,
        message=f"{provider.upper()} BLOCKED: {reason}",
        metadata={"blocked": True, "mode": "production"},
    )
