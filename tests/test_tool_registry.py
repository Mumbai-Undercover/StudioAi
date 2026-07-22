"""
Tests for Centralized Tool Registry.
"""

from packages.infrastructure.tools.fs_tool import FilesystemTool
from packages.infrastructure.tools.registry import ToolRegistry


def test_tool_registry(tmp_path):
    registry = ToolRegistry()
    fs_tool = FilesystemTool(tmp_path)
    registry.register_tool(fs_tool, ["filesystem", "storage"])

    found = registry.find_tools_by_capability("filesystem")
    assert len(found) == 1
    assert found[0].name == "FilesystemTool"

    res = registry.execute_action(
        "FilesystemTool", "write", path="test.txt", content="Hello Registry"
    )
    assert res.exists()
