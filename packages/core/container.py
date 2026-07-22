"""
StudioAI Service Container for Dependency Injection and IoC Management.
"""

from collections.abc import Callable
from typing import Any, TypeVar

from loguru import logger

T = TypeVar("T")


class ServiceContainer:
    """Central Dependency Injection Service Container."""

    _instance: "ServiceContainer | None" = None

    def __init__(self) -> None:
        self._services: dict[type, Any] = {}
        self._factories: dict[type, Callable[[], Any]] = {}

    @classmethod
    def get_instance(cls) -> "ServiceContainer":
        if cls._instance is None:
            cls._instance = ServiceContainer()
        return cls._instance

    def register_singleton(self, service_type: type[T], instance: T) -> None:
        """Register a concrete singleton instance."""
        self._services[service_type] = instance
        logger.debug(f"ServiceContainer registered singleton for {service_type.__name__}")

    def register_factory(self, service_type: type[T], factory: Callable[[], T]) -> None:
        """Register a factory function for service creation."""
        self._factories[service_type] = factory
        logger.debug(f"ServiceContainer registered factory for {service_type.__name__}")

    def resolve(self, service_type: type[T]) -> T:
        """Resolve a service by type."""
        if service_type in self._services:
            return self._services[service_type]

        if service_type in self._factories:
            instance = self._factories[service_type]()
            self._services[service_type] = instance
            return instance

        # Auto-instantiate zero-arg constructor if possible
        try:
            instance = service_type()
            self._services[service_type] = instance
            return instance
        except Exception as e:
            raise KeyError(
                f"ServiceContainer cannot resolve unregistered service: {service_type.__name__}. Error: {e}"
            ) from e

    def reset(self) -> None:
        """Reset container state (for testing)."""
        self._services.clear()
        self._factories.clear()
