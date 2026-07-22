"""
Tests for StudioAI Plugin Discovery and Loader Engine.
"""

from packages.core.plugin_loader import BasePlugin, PluginManager


class MockPlugin(BasePlugin):
    name = "MockPlugin"
    version = "1.0.0"
    description = "Mock plugin for testing"

    def initialize(self, context):
        pass

    def execute(self, action, **kwargs):
        return f"Executed {action}"


def test_plugin_manager_register_and_get():
    mgr = PluginManager()
    plugin = MockPlugin()
    mgr.register_plugin(plugin)

    retrieved = mgr.get_plugin("MockPlugin")
    assert retrieved is not None
    assert retrieved.name == "MockPlugin"
    assert retrieved.execute("test") == "Executed test"


def test_discover_plugins(tmp_path):
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()
    (plugin_dir / "sample_plugin.py").write_text("# sample plugin")

    mgr = PluginManager(plugin_dir=plugin_dir)
    discovered = mgr.discover_plugins()
    assert "sample_plugin" in discovered
