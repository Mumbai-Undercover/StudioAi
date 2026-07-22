"""
Tests for Capability-based Model Router.
"""

from packages.application.model_router import ModelRouter
from packages.infrastructure.providers.gemini_provider import GeminiProvider
from packages.infrastructure.providers.openai_provider import OpenAIProvider


def test_model_router_capability_resolution():
    router = ModelRouter(
        provider_mappings={"architecture": "chatgpt", "research": "gemini"},
        default_fallback="gemini",
    )
    gemini = GeminiProvider()
    openai = OpenAIProvider()

    router.register_provider("gemini", gemini)
    router.register_provider("chatgpt", openai)

    arch_provider = router.route("architecture")
    assert arch_provider is not None
    assert arch_provider.name == "ChatGPT"

    research_provider = router.route("research")
    assert research_provider is not None
    assert research_provider.name == "Gemini"
