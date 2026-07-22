"""
Tests for Model Context Protocol (MCP) Server.
"""

from packages.infrastructure.mcp.mcp_server import StudioAIMCPServer


def test_mcp_server_tools_and_call():
    server = StudioAIMCPServer()
    tools = server.list_mcp_tools()
    assert len(tools) >= 2

    res = server.call_mcp_tool("query_project_graph", {"symbol": "AIProvider"})
    assert res["status"] == "success"
