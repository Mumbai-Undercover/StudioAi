"""Tests for dashboard overview service."""

import pytest

from packages.application.dashboard_overview import DashboardOverviewService, UPCOMING_TASKS


@pytest.fixture
def overview(tmp_path):
    return DashboardOverviewService(str(tmp_path))


class TestDashboardOverview:
    def test_build_returns_sections(self, overview):
        data = overview.build()
        assert len(data.phase_strip) > 0
        assert len(data.adapters) >= 4
        assert len(data.feature_factory) == 7
        assert "Inventory System" in [f["name"] for f in data.feature_factory]

    def test_upcoming_tasks(self):
        assert len(UPCOMING_TASKS) == 4
        assert UPCOMING_TASKS[0]["id"] == "8"

    def test_adapter_status(self, overview):
        adapters = overview._adapter_status()
        names = [a["provider"] for a in adapters]
        assert "unreal" in names
        assert "alpha3d" in names
