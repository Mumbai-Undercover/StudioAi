"""
StudioAI Dynamic Capability-Based Scoring Model Router.
"""

from typing import Any

from loguru import logger

from packages.providers.base import AIProvider


class ModelRouter:
    """Dynamic Scoring Model Router evaluating providers based on context size, language, cost, and offline status."""

    def __init__(
        self,
        provider_mappings: dict[str, str] | None = None,
        default_fallback: str = "gemini",
    ) -> None:
        self.mappings: dict[str, str] = provider_mappings or {
            "architecture": "chatgpt",
            "coding": "groq",
            "autocomplete": "copilot",
            "research": "gemini",
            "writing": "claude",
        }
        self.default_fallback = default_fallback
        self._providers: dict[str, AIProvider] = {}

    def register_provider(self, name: str, provider: AIProvider) -> None:
        """Register an initialized AIProvider instance."""
        self._providers[name.lower()] = provider
        logger.info(f"ModelRouter registered provider: {name}")

    def score_provider(
        self,
        provider: AIProvider,
        target_capability: str,
        language: str | None = None,
        context_length: int = 4000,
        max_cost: float = 10.0,
        require_offline: bool = False,
    ) -> float:
        """Computes a dynamic score for a provider based on task requirements."""
        score = 0.0

        # Offline requirement check
        if require_offline and not provider.supports_offline:
            return -100.0
        if require_offline and provider.supports_offline:
            score += 50.0

        # Context capacity
        if provider.context_window >= context_length:
            score += 20.0
        else:
            score -= 30.0

        # Language match
        if language and language.lower() in [lang.lower() for lang in provider.supported_languages]:
            score += 25.0

        # Cost efficiency (lower cost_score gets higher rating)
        cost_eff = max(0.0, (10.0 - provider.cost_score))
        if provider.cost_score <= max_cost:
            score += cost_eff * 3.0

        # Preference mapping boost
        preferred = self.mappings.get(target_capability.lower())
        if preferred and provider.name.lower() == preferred.lower():
            score += 40.0

        return score

    def route_by_score(
        self,
        target_capability: str,
        language: str | None = None,
        context_length: int = 4000,
        max_cost: float = 10.0,
        require_offline: bool = False,
        register_defaults: bool = False,
    ) -> AIProvider | None:
        """Selects highest scoring provider based on capability constraints."""
        if register_defaults:
            from packages.infrastructure.providers.claude_provider import ClaudeProvider
            from packages.infrastructure.providers.deepseek_provider import DeepSeekProvider
            from packages.infrastructure.providers.gemini_provider import GeminiProvider
            from packages.infrastructure.providers.groq_provider import GroqProvider
            from packages.infrastructure.providers.huggingface_provider import HuggingFaceProvider
            from packages.infrastructure.providers.ollama_provider import OllamaProvider
            from packages.infrastructure.providers.openai_provider import OpenAIProvider
            from packages.infrastructure.providers.opencode_provider import OpenCodeProvider
            from packages.infrastructure.providers.qwen_provider import QwenProvider

            self.register_provider("gemini", GeminiProvider())
            self.register_provider("chatgpt", OpenAIProvider())
            self.register_provider("groq", GroqProvider())
            self.register_provider("ollama", OllamaProvider())
            self.register_provider("claude", ClaudeProvider())
            self.register_provider("deepseek", DeepSeekProvider())
            self.register_provider("qwen", QwenProvider())
            self.register_provider("huggingface", HuggingFaceProvider())
            self.register_provider("opencode", OpenCodeProvider())


        if not self._providers:
            logger.warning("No providers registered in ModelRouter")
            return None

        best_provider: AIProvider | None = None
        best_score: float = -1000.0

        for provider in self._providers.values():
            s = self.score_provider(
                provider,
                target_capability=target_capability,
                language=language,
                context_length=context_length,
                max_cost=max_cost,
                require_offline=require_offline,
            )
            logger.debug(
                f"ModelRouter provider '{provider.name}' score for '{target_capability}': {s:.1f}"
            )
            if s > best_score:
                best_score = s
                best_provider = provider

        if best_provider:
            logger.info(
                f"ModelRouter selected best provider '{best_provider.name}' (score: {best_score:.1f})"
            )
            return best_provider

        return self.route(target_capability)

    def route(self, capability: str) -> AIProvider | None:
        """Resolves provider for given capability (legacy fallback)."""
        provider_key = self.mappings.get(capability.lower(), self.default_fallback)
        provider = self._providers.get(provider_key.lower()) or self._providers.get(
            self.default_fallback.lower()
        )
        return provider

    def execute_routed(self, capability: str, method: str, *args: Any, **kwargs: Any) -> Any:
        """Route capability request using scoring router and execute method."""
        language = kwargs.pop("language", None)
        context_length = kwargs.pop("context_length", 4000)
        require_offline = kwargs.pop("require_offline", False)

        provider = self.route_by_score(
            target_capability=capability,
            language=language,
            context_length=context_length,
            require_offline=require_offline,
        )

        if not provider:
            raise RuntimeError(f"No available AI Provider registered for capability: {capability}")

        target_method = getattr(provider, method, None)
        if not target_method:
            raise AttributeError(f"Provider '{provider.name}' does not implement method '{method}'")

        return target_method(*args, **kwargs)
