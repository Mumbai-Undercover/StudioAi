"""Tests for production adapters and Unreal bridge."""

import os

import pytest

from packages.integrations.adapters import get_adapter
from packages.integrations.adapters.alpha3d_adapter import Alpha3DAdapter
from packages.integrations.adapters.base import AdapterAction
from packages.integrations.adapters.unreal_adapter import UnrealProductionAdapter
from packages.integrations.unreal.bridge import UnrealAutomationBridge, UnrealCommandType


@pytest.fixture(autouse=True)
def mock_studio_mode(monkeypatch):
    monkeypatch.setenv("STUDIOAI_MODE", "mock")


class TestProductionAdapters:
    def test_get_adapter_alpha3d(self):
        adapter = get_adapter("alpha3d")
        assert isinstance(adapter, Alpha3DAdapter)

    def test_get_adapter_krea_alias(self):
        adapter = get_adapter("krea")
        assert isinstance(adapter, Alpha3DAdapter)

    def test_get_adapter_tripo_alias(self):
        adapter = get_adapter("tripo")
        assert isinstance(adapter, Alpha3DAdapter)

    def test_get_adapter_meshy_alias(self):
        adapter = get_adapter("meshy")
        assert isinstance(adapter, Alpha3DAdapter)

    def test_get_adapter_unknown_raises(self):
        with pytest.raises(ValueError, match="Unknown production adapter"):
            get_adapter("nonexistent")

    def test_alpha3d_create_simulated_texture(self):
        adapter = Alpha3DAdapter()
        result = adapter.create("TestProp", {"prompt": "A barrel", "asset_type": "PNG"})
        assert result.success
        assert result.output_path.endswith(".png")

    def test_alpha3d_create_simulated_mesh(self):
        adapter = Alpha3DAdapter()
        result = adapter.create("SK_Test", {"prompt": "hero", "asset_type": "SKELETAL_MESH"})
        assert result.success
        assert result.output_path.endswith(".glb")

    def test_alpha3d_validate(self, tmp_path):
        f = tmp_path / "test.png"
        f.write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 128)
        adapter = Alpha3DAdapter()
        result = adapter.validate(str(f))
        assert result.success

    def test_unreal_adapter_create_queues_command(self):
        adapter = UnrealProductionAdapter()
        result = adapter.create("BP_Test", {"asset_type": "Blueprint", "content_path": "/Game/Test/BP_Test"})
        assert result.success
        assert result.metadata.get("queued") or result.unreal_path


class TestUnrealBridge:
    def test_submit_command(self, tmp_path):
        bridge = UnrealAutomationBridge(
            command_dir=tmp_path / "commands",
            result_dir=tmp_path / "results",
        )
        cmd = bridge.create_blueprint("BP_Test", "/Game/Test/BP_Test", "Actor")
        assert (tmp_path / "commands" / f"{cmd.id}.json").exists()

    def test_simulated_processing(self, tmp_path):
        bridge = UnrealAutomationBridge(
            command_dir=tmp_path / "commands",
            result_dir=tmp_path / "results",
        )
        cmd = bridge.import_asset("/tmp/test.fbx", "/Game/Test/SM_Test")
        result = bridge.process_command_simulated(cmd.id)
        assert result.status == "COMPLETED"
        assert result.result["success"]

    def test_list_pending(self, tmp_path):
        bridge = UnrealAutomationBridge(
            command_dir=tmp_path / "commands",
            result_dir=tmp_path / "results",
        )
        bridge.create_material("M_Test", "/Game/Test/M_Test")
        pending = bridge.list_pending()
        assert len(pending) == 1
