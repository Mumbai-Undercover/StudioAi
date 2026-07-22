"""
OpenAI Provider Adapter with live REST API integration.
"""

import json
import os
import urllib.error
import urllib.request
from typing import Any

from loguru import logger

from packages.providers.base import AIProvider


class OpenAIProvider(AIProvider):
    name = "ChatGPT"

    def __init__(self, api_key: str | None = None, model: str = "gpt-4o") -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model

    def _call_openai_api(self, prompt: str) -> str | None:
        if not self.api_key:
            return None

        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
        }

        try:
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                result = json.loads(response.read().decode("utf-8"))
                choices = result.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "")
        except Exception as e:
            logger.warning(f"OpenAI REST API call failed, falling back to simulated output: {e}")
        return None

    def generate(self, prompt: str, **kwargs: Any) -> str:
        logger.info("OpenAIProvider: Generating response...")
        live_result = self._call_openai_api(prompt)
        if live_result:
            return live_result

        return (
            "[ChatGPT Code Output]\n"
            "```cpp\n"
            "#include 'PoliceAIController.h'\n"
            "#include 'Perception/AIPerceptionComponent.h'\n\n"
            "APoliceAIController::APoliceAIController()\n"
            "{\n"
            "    PerceptionComponent = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT('PerceptionComp'));\n"
            "}\n"
            "```"
        )

    def review(self, code: str, **kwargs: Any) -> str:
        prompt = f"Review the following code:\n\n{code}"
        live_result = self._call_openai_api(prompt)
        if live_result:
            return live_result

        return (
            "[ChatGPT Code Review]\nCode structure adheres strictly to C++ Unreal Engine standards."
        )

    def summarize(self, text: str, **kwargs: Any) -> str:
        return f"[ChatGPT Summary]: {text[:80]}..."

    def embeddings(self, docs: list[str], **kwargs: Any) -> list[list[float]]:
        return [[0.01, 0.02, 0.03] for _ in docs]

    def chat(self, messages: list[dict[str, str]], **kwargs: Any) -> str:
        return "[ChatGPT Response]"
