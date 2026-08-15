"""
StudioAI Provider Capability Registry and Cost Optimizer Matrix.
"""

from pydantic import BaseModel, Field


class ProviderCapabilityProfile(BaseModel):
    name: str
    strengths: list[str] = Field(default_factory=list)
    speed_rating: float = 5.0  # 1.0 = slow, 10.0 = ultra-fast
    cost_per_1k_tokens: float = 0.002
    context_window: int = 32000
    supports_offline: bool = False


class CapabilityRegistry:
    """Registry measuring provider strengths, latency, cost, and offline availability."""

    _instance: "CapabilityRegistry | None" = None

    def __init__(self) -> None:
        self._profiles: dict[str, ProviderCapabilityProfile] = {}
        self._register_default_profiles()

    @classmethod
    def get_instance(cls) -> "CapabilityRegistry":
        if cls._instance is None:
            cls._instance = CapabilityRegistry()
        return cls._instance

    def _register_default_profiles(self) -> None:
        self.register_profile(
            ProviderCapabilityProfile(
                name="ChatGPT",
                strengths=["architecture", "review", "planning"],
                speed_rating=7.0,
                cost_per_1k_tokens=0.005,
                context_window=128000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="Gemini",
                strengths=["research", "long_context", "multimodal"],
                speed_rating=8.0,
                cost_per_1k_tokens=0.001,
                context_window=1000000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="Groq",
                strengths=["speed", "coding", "fast_inference"],
                speed_rating=10.0,
                cost_per_1k_tokens=0.0008,
                context_window=32000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="Ollama",
                strengths=["offline", "coding", "privacy"],
                speed_rating=6.0,
                cost_per_1k_tokens=0.0,
                context_window=32000,
                supports_offline=True,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="Claude",
                strengths=["writing", "documentation", "reasoning"],
                speed_rating=7.5,
                cost_per_1k_tokens=0.003,
                context_window=200000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="DeepSeek",
                strengths=["architecture", "coding", "math"],
                speed_rating=8.5,
                cost_per_1k_tokens=0.001,
                context_window=64000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="Qwen",
                strengths=["coding", "multilingual", "offline"],
                speed_rating=7.0,
                cost_per_1k_tokens=0.0012,
                context_window=32000,
                supports_offline=True,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="SuperCode",
                strengths=["cli_autonomy", "coding", "agentic_workflow", "fullstack"],
                speed_rating=9.5,
                cost_per_1k_tokens=0.0015,
                context_window=200000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="OpenCode",
                strengths=["cli_autonomy", "coding", "agentic_workflow", "fullstack", "terminal_agent"],
                speed_rating=9.2,
                cost_per_1k_tokens=0.0015,
                context_window=200000,
                supports_offline=False,
            )
        )
        self.register_profile(
            ProviderCapabilityProfile(
                name="Modly",
                strengths=["3d_mesh_generation", "ai_modeling", "local_inference", "game_asset", "character_mesh"],
                speed_rating=7.5,
                cost_per_1k_tokens=0.0,
                context_window=0,
                supports_offline=True,
            )
        )



    def register_profile(self, profile: ProviderCapabilityProfile) -> None:
        self._profiles[profile.name.lower()] = profile

    def get_profile(self, name: str) -> ProviderCapabilityProfile | None:
        return self._profiles.get(name.lower())

    def list_profiles(self) -> list[ProviderCapabilityProfile]:
        return list(self._profiles.values())

    def find_best_provider_for_capability(
        self, capability: str, max_cost: float = 10.0, require_offline: bool = False
    ) -> str:
        """Cost Optimizer: Finds provider maximizing strength and speed while respecting cost and offline constraints."""
        best_name = "gemini"
        best_score = -1000.0

        for _name, p in self._profiles.items():
            if require_offline and not p.supports_offline:
                continue
            if p.cost_per_1k_tokens > max_cost:
                continue

            score = p.speed_rating * 2.0
            if capability.lower() in [s.lower() for s in p.strengths]:
                score += 50.0

            # Cost penalty
            score -= p.cost_per_1k_tokens * 1000.0

            if score > best_score:
                best_score = score
                best_name = p.name

        return best_name
