"""Tests for Unreal command queue deduplication."""

import json

import pytest

from packages.integrations.unreal.bridge import UnrealAutomationBridge, UnrealCommand, UnrealCommandType


@pytest.fixture
def bridge(tmp_path):
    cmd_dir = tmp_path / "commands"
    res_dir = tmp_path / "results"
    return UnrealAutomationBridge(game_root=tmp_path, command_dir=cmd_dir, result_dir=res_dir)


class TestUnrealQueueDedupe:
    def test_submit_deduplicates(self, bridge):
        cmd1 = UnrealCommand(action=UnrealCommandType.CREATE_ASSET, asset_name="BP_Test", content_path="/Game/Test/BP_Test")
        cmd2 = UnrealCommand(action=UnrealCommandType.CREATE_ASSET, asset_name="BP_Test", content_path="/Game/Test/BP_Test")
        r1 = bridge.submit(cmd1)
        r2 = bridge.submit(cmd2)
        assert r1.id == r2.id
        assert bridge.queue_stats()["total_pending"] == 1

    def test_dedupe_removes_duplicates(self, bridge):
        for i in range(3):
            path = bridge.command_dir / f"dup_{i}.json"
            path.write_text(json.dumps({
                "id": f"dup_{i}",
                "action": "CREATE_ASSET",
                "asset_name": "BP_Same",
                "content_path": "/Game/Same/BP_Same",
                "status": "PENDING",
            }), encoding="utf-8")
        result = bridge.dedupe_queue(archive=False)
        assert result["removed_duplicates"] == 2
        assert result["unique_pending"] == 1
