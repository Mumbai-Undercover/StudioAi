"""
Tests for Granular Permission Sandbox.
"""

import pytest

from packages.core.sandbox import AgentPermissionSandbox, PermissionDeniedException


def test_permission_sandbox():
    assert AgentPermissionSandbox.validate_permission("Architect", "fs.read") is True
    assert AgentPermissionSandbox.validate_permission("Architect", "shell.exec") is False

    with pytest.raises(PermissionDeniedException):
        AgentPermissionSandbox.enforce_permission("Architect", "shell.exec")
