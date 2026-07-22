"""
Tests for ServiceContainer Dependency Injection.
"""

from packages.application.model_router import ModelRouter
from packages.core.container import ServiceContainer


def test_service_container_singleton():
    container = ServiceContainer()
    container.reset()

    router1 = container.resolve(ModelRouter)
    router2 = container.resolve(ModelRouter)

    assert router1 is router2
