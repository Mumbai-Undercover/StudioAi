"""
Tests for DeepSeek, Qwen, and HuggingFace Providers.
"""

from packages.infrastructure.providers.deepseek_provider import DeepSeekProvider
from packages.infrastructure.providers.huggingface_provider import HuggingFaceProvider
from packages.infrastructure.providers.qwen_provider import QwenProvider


def test_new_providers():
    deepseek = DeepSeekProvider()
    qwen = QwenProvider()
    hf = HuggingFaceProvider()

    assert deepseek.health_check()
    assert qwen.health_check()
    assert hf.health_check()

    assert "DeepSeek" in deepseek.generate("test prompt")
    assert "Qwen" in qwen.generate("test prompt")
    assert "HuggingFace" in hf.generate("test prompt")
