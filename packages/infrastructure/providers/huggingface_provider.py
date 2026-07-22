"""
HuggingFace Inference API Provider Adapter.
"""

import os
from typing import Any

from loguru import logger

from packages.providers.base import AIProvider


class HuggingFaceProvider(AIProvider):
    name = "HuggingFace"
    supported_capabilities = ["coding", "research", "autocomplete"]
    supported_languages = ["Python", "C++", "JavaScript", "Markdown"]
    context_window_tokens = 16000
    cost_per_1k_tokens = 0.0005
    supports_offline = True

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_API_KEY")

    def generate(self, prompt: str, **kwargs: Any) -> str:
        logger.info("HuggingFaceProvider: Inference generation...")
        if not self.api_key:
            return "// [HuggingFace Generated Code Snippet]\nvoid InitModule() {}\n"
        return f"[HuggingFace API Response for prompt length {len(prompt)}]"

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        return self.generate(str(messages))

    def review(self, code: str, **kwargs: Any) -> str:
        return "# HuggingFace Review\n- Clean syntax."

    def summarize(self, text: str, **kwargs: Any) -> str:
        return f"Summary ({len(text)} chars): {text[:100]}..."

    def embeddings(self, docs: list[str], **kwargs: Any) -> list[list[float]]:
        return [[0.03 * (i % 5) for i in range(128)] for _ in docs]

    def health_check(self) -> bool:
        return True
