"""Production tool adapters for StudioAI 3D pipeline."""

from packages.integrations.adapters.base import AdapterAction, AdapterResult, BaseProductionAdapter
from packages.integrations.adapters.blender_adapter import BlenderAdapter
from packages.integrations.adapters.cascadeur_adapter import CascadeurAdapter
from packages.integrations.adapters.houdini_adapter import HoudiniAdapter
from packages.integrations.adapters.alpha3d_adapter import Alpha3DAdapter
from packages.integrations.adapters.krea_adapter import KreaAdapter
from packages.integrations.adapters.tripo_adapter import TripoAdapter
from packages.integrations.adapters.ludus_adapter import LudusAdapter
from packages.integrations.adapters.modly_adapter import ModlyAdapter
from packages.integrations.adapters.unreal_adapter import UnrealProductionAdapter
from packages.integrations.adapters.zbrush_adapter import ZBrushAdapter

__all__ = [
    "AdapterAction",
    "AdapterResult",
    "BaseProductionAdapter",
    "BlenderAdapter",
    "CascadeurAdapter",
    "HoudiniAdapter",
    "LudusAdapter",
    "Alpha3DAdapter",
    "KreaAdapter",
    "ModlyAdapter",
    "TripoAdapter",
    "UnrealProductionAdapter",
    "ZBrushAdapter",
    "get_adapter",
]

_ADAPTERS: dict[str, type[BaseProductionAdapter]] = {
    "alpha3d": Alpha3DAdapter,
    "krea": Alpha3DAdapter,  # deferred — routes to Alpha3D
    "meshy": Alpha3DAdapter,  # legacy alias
    "tripo": Alpha3DAdapter,  # deferred — routes to Alpha3D
    "modly": ModlyAdapter,
    "blender": BlenderAdapter,
    "zbrush": ZBrushAdapter,
    "houdini": HoudiniAdapter,
    "cascadeur": CascadeurAdapter,
    "ludus": LudusAdapter,
    "unreal": UnrealProductionAdapter,
}


def get_adapter(provider: str) -> BaseProductionAdapter:
    """Return a production adapter instance by provider name."""
    cls = _ADAPTERS.get(provider.lower())
    if cls is None:
        raise ValueError(f"Unknown production adapter: {provider}. Available: {list(_ADAPTERS)}")
    return cls()
