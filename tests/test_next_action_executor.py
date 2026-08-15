"""Tests for Next Action Executor."""

import pytest

from packages.application.next_action_engine import NextActionEngine
from packages.application.next_action_executor import NextActionExecutor


class TestNextActionExecutor:
    def test_execute_returns_result(self, tmp_path):
        executor = NextActionExecutor(str(tmp_path))
        result = executor.execute()
        assert result.action["title"]
        assert result.message
        assert isinstance(result.success, bool)

    def test_dedupe_action(self, tmp_path, monkeypatch):
        engine = NextActionEngine(str(tmp_path))
        monkeypatch.setattr(
            engine,
            "analyze",
            lambda: engine.analyze.__wrapped__(engine) if hasattr(engine.analyze, "__wrapped__") else None,
        )
        from packages.application.next_action_engine import RecommendedAction

        executor = NextActionExecutor(str(tmp_path))
        monkeypatch.setattr(
            executor.engine,
            "analyze",
            lambda: RecommendedAction(
                id="act_dedupe_unreal_queue",
                title="Dedupe Unreal Command Queue",
                reason="test",
                category="UNREAL_INTEGRATION",
            ),
        )
        result = executor.execute()
        assert result.success is True
        assert result.navigate == "unreal"
        assert "duplicate" in result.detail.lower() or "unique" in result.detail.lower()

    def test_resolve_feature_prefers_blocked_dep(self):
        from packages.application.next_action_engine import RecommendedAction

        action = RecommendedAction(
            id="act_complete_police_pursuit",
            title="Complete Police Pursuit",
            reason="blocked",
            blocked_by=["Traffic System", "Police Vehicle"],
        )
        assert NextActionExecutor._resolve_feature(action) == "Traffic System"

    def test_execute_endpoint(self):
        from fastapi.testclient import TestClient
        from packages.infrastructure.web.server import app

        client = TestClient(app)
        res = client.post("/api/v3/production-os/next-action/execute")
        assert res.status_code == 200
        body = res.json()
        assert "success" in body
        assert "action" in body
        assert body["action"]["title"]
