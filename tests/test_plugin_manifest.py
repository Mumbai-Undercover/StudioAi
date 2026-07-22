"""
Tests for PluginManifestEngine.
"""

from packages.core.plugin_manifest import PluginManifestEngine


def test_plugin_manifest_loading(tmp_path):
    manifest_p = tmp_path / "plugin.yaml"
    manifest_p.write_text(
        "name: unreal\nversion: 1.0.0\ncapabilities:\n  - build\n  - cook\n", encoding="utf-8"
    )

    manifest = PluginManifestEngine.load_manifest(tmp_path)
    assert manifest is not None
    assert manifest.name == "unreal"
    assert "build" in manifest.capabilities
