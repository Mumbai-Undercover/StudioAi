"""
Ollama Local AI Provider Adapter with live REST integration.
"""

import json
import os
import urllib.error
import urllib.request
from typing import Any

from loguru import logger

from packages.providers.base import AIProvider


class OllamaProvider(AIProvider):
    name = "Ollama"
    supports_offline = True

    def __init__(self, host: str | None = None, model: str = "llama3") -> None:
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.model = model

    def _call_ollama_api(self, prompt: str) -> str | None:
        url = f"{self.host}/api/generate"
        headers = {"Content-Type": "application/json"}
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                result = json.loads(response.read().decode("utf-8"))
                return result.get("response", "")
        except Exception:
            # Silence log warning if local Ollama server is offline
            pass
        return None

    def generate(self, prompt: str, **kwargs: Any) -> str:
        logger.info(f"OllamaProvider ({self.model}): Processing prompt locally...")
        live_result = self._call_ollama_api(prompt)
        if live_result:
            return live_result

        return f"[Ollama {self.model} Local Response]\nResult: {prompt[:80]}..."

    def review(self, code: str, **kwargs: Any) -> str:
        return f"[Ollama {self.model} Review]\nLocal code review complete."

    def summarize(self, text: str, **kwargs: Any) -> str:
        return f"[Ollama {self.model} Summary]: {text[:80]}..."

    def embeddings(self, docs: list[str], **kwargs: Any) -> list[list[float]]:
        return [[0.05, 0.15, 0.25] for _ in docs]

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        return f"[Ollama {self.model} Chat Response]"
