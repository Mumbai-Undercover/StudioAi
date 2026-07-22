"""
Tests for GitHub, Docker, and Python Tools.
"""

from packages.infrastructure.tools.docker_tool import DockerTool
from packages.infrastructure.tools.github_tool import GitHubTool
from packages.infrastructure.tools.python_tool import PythonTool


def test_new_tools():
    github = GitHubTool()
    docker = DockerTool()
    py_tool = PythonTool()

    pr = github.create_pull_request("Test PR", "Body", "feature-branch")
    assert pr["id"] == 101

    assert docker.name == "DockerTool"
    assert py_tool.name == "PythonTool"
