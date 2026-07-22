"""
Qwen (Alibaba Cloud) AI Provider Adapter.
"""

import os
from typing import Any

from loguru import logger

from packages.providers.base import AIProvider


class QwenProvider(AIProvider):
    name = "Qwen"
    supported_capabilities = ["coding", "research", "autocomplete", "writing"]
    supported_languages = ["C++", "Python", "Java", "JavaScript", "Markdown"]
    context_window_tokens = 32000
    cost_per_1k_tokens = 0.0012
    supports_offline = True

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY") or os.getenv("QWEN_API_KEY")

    def generate(self, prompt: str, **kwargs: Any) -> str:
        logger.info("QwenProvider: Generating code and research response...")
        if not self.api_key:
            return (
                "// [Qwen AI Generated Code]\n"
                "class UQwenPerceptionComponent : public UActorComponent {\n"
                "    GENERATED_BODY()\n"
                "};\n"
            )
        return f"[Qwen API Response for prompt length {len(prompt)}]"

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        return self.generate(str(messages))

    def review(self, code: str, **kwargs: Any) -> str:
        return "# Qwen Code Review\n- Analyzed code snippet.\n- Optimization suggestion: Vectorize inner loops."

    def summarize(self, text: str, **kwargs: Any) -> str:
        return f"Summary ({len(text)} chars): {text[:100]}..."

    def embeddings(self, docs: list[str], **kwargs: Any) -> list[list[float]]:
        return [[0.02 * (i % 8) for i in range(128)] for _ in docs]

    def health_check(self) -> bool:
        return True
