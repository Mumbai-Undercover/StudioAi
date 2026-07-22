"""
Provider Integration Tests (Mock & Live Provider Support).
"""

from packages.infrastructure.providers.claude_provider import ClaudeProvider
from packages.infrastructure.providers.deepseek_provider import DeepSeekProvider
from packages.infrastructure.providers.gemini_provider import GeminiProvider
from packages.infrastructure.providers.groq_provider import GroqProvider
from packages.infrastructure.providers.huggingface_provider import HuggingFaceProvider
from packages.infrastructure.providers.ollama_provider import OllamaProvider
from packages.infrastructure.providers.openai_provider import OpenAIProvider
from packages.infrastructure.providers.qwen_provider import QwenProvider


def test_all_providers_contract_compliance():
    providers = [
        OpenAIProvider(),
        GeminiProvider(),
        GroqProvider(),
        OllamaProvider(),
        ClaudeProvider(),
        DeepSeekProvider(),
        QwenProvider(),
        HuggingFaceProvider(),
    ]

    for p in providers:
        assert p.name is not None
        assert p.health_check() is True
        gen_res = p.generate("Write C++ class")
        assert len(gen_res) > 0

        rev_res = p.review("void foo() {}")
        assert len(rev_res) > 0

        sum_res = p.summarize("Documentation text snippet")
        assert len(sum_res) > 0

        emb_res = p.embeddings(["document 1", "document 2"])
        assert len(emb_res) == 2
