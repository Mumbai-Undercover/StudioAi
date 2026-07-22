"""
Provider Health Manager and Circuit Breaker for StudioAI v1.0.
"""

import time
from typing import Any

from loguru import logger

from packages.providers.base import AIProvider


class CircuitBreakerOpenException(Exception):
    """Raised when a circuit breaker is open for a failing provider."""

    pass


class CircuitBreaker:
    """Implements Circuit Breaker pattern with threshold failure detection and recovery cooldown."""

    def __init__(self, failure_threshold: int = 3, recovery_cooldown_seconds: float = 60.0) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_cooldown_seconds = recovery_cooldown_seconds
        self.failure_count: int = 0
        self.last_failure_time: float = 0.0
        self.state: str = "CLOSED"  # CLOSED, OPEN, HALF-OPEN

    def record_success(self) -> None:
        self.failure_count = 0
        self.state = "CLOSED"

    def record_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(
                f"CircuitBreaker TRIP: State set to OPEN (failures: {self.failure_count})"
            )

    def can_execute(self) -> bool:
        if self.state == "CLOSED":
            return True
        if self.state == "OPEN":
            if time.time() - self.last_failure_time > self.recovery_cooldown_seconds:
                self.state = "HALF-OPEN"
                logger.info(
                    "CircuitBreaker state transition: OPEN -> HALF-OPEN (Testing provider recovery)"
                )
                return True
            return False
        return True  # HALF-OPEN allows test execution


class ProviderHealthManager:
    """Manages health status, latency tracking, and circuit breakers for registered AI Providers."""

    _instance: "ProviderHealthManager | None" = None

    def __init__(self) -> None:
        self._breakers: dict[str, CircuitBreaker] = {}
        self._latencies: dict[str, float] = {}

    @classmethod
    def get_instance(cls) -> "ProviderHealthManager":
        if cls._instance is None:
            cls._instance = ProviderHealthManager()
        return cls._instance

    def get_breaker(self, provider_name: str) -> CircuitBreaker:
        name = provider_name.lower()
        if name not in self._breakers:
            self._breakers[name] = CircuitBreaker()
        return self._breakers[name]

    def record_call(self, provider: AIProvider, func: Any, *args: Any, **kwargs: Any) -> Any:
        """Executes provider call wrapped with Circuit Breaker and latency monitoring."""
        name = provider.name.lower()
        breaker = self.get_breaker(name)

        if not breaker.can_execute():
            logger.warning(
                f"ProviderHealthManager: Circuit breaker OPEN for '{provider.name}'. Skipping provider."
            )
            raise CircuitBreakerOpenException(
                f"Circuit breaker OPEN for provider '{provider.name}'"
            )

        t0 = time.time()
        try:
            res = func(*args, **kwargs)
            duration = time.time() - t0
            self._latencies[name] = duration
            breaker.record_success()
            return res
        except Exception as e:
            breaker.record_failure()
            logger.error(f"ProviderHealthManager: Provider '{provider.name}' call failed: {e}")
            raise e
