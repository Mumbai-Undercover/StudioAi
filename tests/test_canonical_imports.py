"""
Tests for Canonical Imports across providers, tools, knowledge, and memory packages.
"""

from packages.knowledge.indexer import KnowledgeIndexer
from packages.memory.store import ProjectMemoryStore
from packages.providers.openai import OpenAIProvider
from packages.tools.filesystem import FilesystemTool


def test_canonical_imports_resolution():
    p = OpenAIProvider()
    assert p.name == "ChatGPT"

    tool = FilesystemTool()
    assert tool.name == "FilesystemTool"

    indexer = KnowledgeIndexer()
    assert indexer is not None

    mem = ProjectMemoryStore()
    assert mem is not None
