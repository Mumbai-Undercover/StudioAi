"""Tests for production vs mock mode enforcement."""

import os

import pytest

from packages.core.production_mode import StudioAIMode, get_studio_mode, is_production_mode
from packages.integrations.adapters.alpha3d_adapter import Alpha3DAdapter
from packages.integrations.adapters.unreal_adapter import UnrealProductionAdapter


@pytest.fixture
def mock_mode(monkeypatch):
    monkeypatch.setenv("STUDIOAI_MODE", "mock")


@pytest.fixture
def production_mode(monkeypatch):
    monkeypatch.setenv("STUDIOAI_MODE", "production")


class TestProductionMode:
    def test_default_is_production(self, monkeypatch):
        monkeypatch.delenv("STUDIOAI_MODE", raising=False)
        assert is_production_mode()

    def test_mock_mode(self, mock_mode):
        assert get_studio_mode() == StudioAIMode.MOCK

    def test_alpha3d_blocked_in_production(self, production_mode, monkeypatch):
        monkeypatch.delenv("ALPHA3D_API_KEY", raising=False)
        result = Alpha3DAdapter().create("PoliceOfficer", {"prompt": "officer", "asset_type": "PNG"})
        assert result.success is False
        assert result.metadata.get("blocked")

    def test_alpha3d_simulated_in_mock(self, mock_mode, monkeypatch):
        monkeypatch.delenv("ALPHA3D_API_KEY", raising=False)
        result = Alpha3DAdapter().create("PoliceOfficer", {"prompt": "officer", "asset_type": "PNG"})
        assert result.success
        assert result.metadata.get("simulated")

    def test_unreal_queue_not_success_in_production(self, production_mode):
        adapter = UnrealProductionAdapter()
        result = adapter.create(
            "BP_StudioAI_ProdMode_NoSuchAsset_99999",
            {"asset_type": "Blueprint", "content_path": "/Game/StudioAI/Tests/BP_StudioAI_ProdMode_NoSuchAsset_99999"},
        )
        if result.metadata.get("queued"):
            assert result.success is False
        else:
            assert result.metadata.get("verified") is True
