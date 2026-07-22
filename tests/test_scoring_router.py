"""
Tests for Dynamic Capability-Based Scoring Model Router.
"""

from packages.application.model_router import ModelRouter
from packages.infrastructure.providers.gemini_provider import GeminiProvider
from packages.infrastructure.providers.ollama_provider import OllamaProvider


def test_scoring_model_router():
    router = ModelRouter()
    gemini = GeminiProvider()
    ollama = OllamaProvider()

    router.register_provider("gemini", gemini)
    router.register_provider("ollama", ollama)

    # Test offline requirement routing
    offline_provider = router.route_by_score("coding", require_offline=True)
    assert offline_provider is not None
    assert offline_provider.name == "Ollama"
