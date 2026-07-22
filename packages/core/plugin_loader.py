"""
StudioAI Dynamic Plugin Discovery & Management Engine.
"""

import importlib
import importlib.util
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

from loguru import logger


class BasePlugin(ABC):
    """Abstract Base Class for all StudioAI Plugins."""

    name: str = "BasePlugin"
    version: str = "0.1.0"
    description: str = "Base plugin interface"

    @abstractmethod
    def initialize(self, context: dict[str, Any]) -> None:
        """Initialize plugin state and capabilities."""
        pass

    @abstractmethod
    def execute(self, action: str, **kwargs: Any) -> Any:
        """Execute plugin capability."""
        pass


class PluginManager:
    """Discovers, loads, and manages StudioAI plugins."""

    def __init__(self, plugin_dir: Path | str = "plugins") -> None:
        self.plugin_dir = Path(plugin_dir)
        self._loaded_plugins: dict[str, BasePlugin] = {}

    def discover_plugins(self) -> list[str]:
        """Scans the plugins directory for Python modules/packages."""
        discovered: list[str] = []
        if not self.plugin_dir.exists():
            return discovered

        for item in self.plugin_dir.iterdir():
            if item.is_dir() and (item / "__init__.py").exists():
                discovered.append(item.name)
            elif item.is_file() and item.suffix == ".py" and not item.name.startswith("__"):
                discovered.append(item.stem)

        return discovered

    def load_plugin_from_file(self, file_path: Path) -> BasePlugin | None:
        """Loads a plugin dynamically from a file path."""
        try:
            module_name = f"studio_plugin_{file_path.stem}"
            spec = importlib.util.spec_from_file_location(module_name, file_path)
            if not spec or not spec.loader:
                return None

            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            for item_name in dir(module):
                item = getattr(module, item_name)
                if (
                    isinstance(item, type)
                    and issubclass(item, BasePlugin)
                    and item is not BasePlugin
                ):
                    instance = item()
                    self._loaded_plugins[instance.name] = instance
                    logger.info(f"Loaded plugin: {instance.name} v{instance.version}")
                    return instance
        except Exception as e:
            logger.error(f"Failed to load plugin from {file_path}: {e}")
        return None

    def register_plugin(self, plugin: BasePlugin) -> None:
        """Registers a plugin instance directly."""
        self._loaded_plugins[plugin.name] = plugin
        logger.info(f"Registered plugin: {plugin.name} v{plugin.version}")

    def get_plugin(self, name: str) -> BasePlugin | None:
        """Retrieves a loaded plugin by name."""
        return self._loaded_plugins.get(name)

    def list_plugins(self) -> dict[str, BasePlugin]:
        """Returns all currently loaded plugins."""
        return self._loaded_plugins.copy()
