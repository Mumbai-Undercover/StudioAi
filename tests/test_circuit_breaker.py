"""
Tests for Provider Health Manager and Circuit Breaker.
"""

from packages.infrastructure.providers.health import CircuitBreaker


def test_circuit_breaker_trip_and_cooldown():
    breaker = CircuitBreaker(failure_threshold=2, recovery_cooldown_seconds=0.1)
    assert breaker.can_execute() is True

    breaker.record_failure()
    assert breaker.can_execute() is True

    breaker.record_failure()
    assert breaker.can_execute() is False  # Tripped OPEN

    # Wait for cooldown
    import time

    time.sleep(0.15)
    assert breaker.can_execute() is True  # Transitioned to HALF-OPEN
