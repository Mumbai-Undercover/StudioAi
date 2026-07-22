"""
Resilience, Error Handling, and Retry Fallback Tests.
"""

import pytest

from packages.application.model_router import ModelRouter
from packages.infrastructure.tools.shell_tool import ShellTool


def test_model_router_unregistered_capability_error():
    router = ModelRouter()
    # Should raise RuntimeError when no providers exist
    with pytest.raises(RuntimeError):
        router.execute_routed("invalid_capability", "generate", "prompt")


def test_shell_tool_command_timeout_recovery():
    shell = ShellTool()
    # Fast 1-second timeout test using python sleep 5
    res = shell.run_command('python -c "import time; time.sleep(5)"', timeout_seconds=1)
    assert res["success"] is False
    assert "timed out" in res["stderr"].lower() or res["exit_code"] != 0
