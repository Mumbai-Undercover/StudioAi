"""
Tests for Security Vault and Metrics Collector.
"""

from packages.core.observability import MetricsCollector
from packages.core.security import SecurityVault


def test_security_and_observability():
    vault = SecurityVault()
    sec = vault.get_secret("NON_EXISTENT_KEY", "default_val")
    assert sec == "default_val"

    metrics = MetricsCollector.get_instance()
    metrics.record_token_usage("Gemini", 1000, 0.002)
    summary = metrics.summary()

    assert summary["total_tokens_used"] >= 1000
    assert summary["total_cost_usd"] > 0.0
