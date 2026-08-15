"""
Tests for External Tool Abstractions (Git, Filesystem, Shell, Unreal).
"""

from packages.infrastructure.tools.fs_tool import FilesystemTool
from packages.infrastructure.tools.shell_tool import ShellTool
from packages.infrastructure.tools.unreal_tool import UnrealTool


def test_fs_tool_write_and_read(tmp_path):
    fs = FilesystemTool(root_path=tmp_path)
    written = fs.write_file("sub/test.txt", "Hello StudioAI")
    assert written.exists()

    content = fs.read_file("sub/test.txt")
    assert content == "Hello StudioAI"


def test_shell_tool_execution():
    shell = ShellTool()
    res = shell.run_command("python --version")
    assert res["success"] is True


def test_unreal_tool_simulation(monkeypatch):
    monkeypatch.setenv("STUDIOAI_MODE", "mock")
    unreal = UnrealTool()
    res = unreal.build_project("Game.uproject")
    assert res["success"] is True
    assert res.get("status") == "SIMULATED"


def test_unreal_tool_generators():
    unreal = UnrealTool()
    npc_res = unreal.generate_npc("PoliceOfficer")
    assert "APoliceOfficerAIController" in npc_res["header"]

    quest_res = unreal.generate_quest("BankHeist")
    assert "FBankHeistObjective" in quest_res["header"]

    char_res = unreal.generate_character("UndercoverAgent")
    assert "AUndercoverAgentCharacter" in char_res["header"]

    test_code = unreal.generate_automation_test("PerceptionSanity")
    assert "IMPLEMENT_SIMPLE_AUTOMATION_TEST" in test_code
