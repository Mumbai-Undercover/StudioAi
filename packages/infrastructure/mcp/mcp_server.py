"""
StudioAI Model Context Protocol (MCP) Server Endpoint.
"""

from typing import Any

from loguru import logger

from packages.application.project_graph import ProjectKnowledgeGraph
from packages.infrastructure.knowledge.indexer import KnowledgeIndexer
from packages.infrastructure.tools.registry import ToolRegistry


class StudioAIMCPServer:
    """Model Context Protocol (MCP) Compatible JSON-RPC Server Interface."""

    def __init__(self) -> None:
        self.tool_registry = ToolRegistry.get_instance()
        self.graph = ProjectKnowledgeGraph.get_instance()
        self.indexer = KnowledgeIndexer()

    def list_mcp_tools(self) -> list[dict[str, Any]]:
        """Lists available MCP tools exposed by StudioAI."""
        tools = []
        for name, tool in self.tool_registry.list_tools().items():
            tools.append(
                {
                    "name": name,
                    "description": tool.description,
                    "parameters": {"type": "object", "properties": {}},
                }
            )
        tools.append(
            {
                "name": "query_project_graph",
                "description": "Query StudioAI Project Knowledge Graph for symbol dependencies",
                "parameters": {"type": "object", "properties": {"symbol": {"type": "string"}}},
            }
        )
        tools.append(
            {
                "name": "search_knowledge_base",
                "description": "Search StudioAI document knowledge index using TF-IDF ranking",
                "parameters": {"type": "object", "properties": {"query": {"type": "string"}}},
            }
        )
        return tools

    def call_mcp_tool(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Executes an MCP tool call by name."""
        logger.info(f"MCP Server processing call to tool '{tool_name}'")

        if tool_name == "query_project_graph":
            symbol = arguments.get("symbol", "")
            results = self.graph.get_dependents(symbol)
            return {"status": "success", "results": results}

        if tool_name == "search_knowledge_base":
            query = arguments.get("query", "")
            chunks = self.indexer.search_chunks_ranked(query, top_k=3)
            return {
                "status": "success",
                "results": [{"file": c.filepath, "content": c.content[:200]} for c in chunks],
            }

        # Route through ToolRegistry
        if tool_name in self.tool_registry.list_tools():
            action = arguments.get("action", "execute")
            res = self.tool_registry.execute_action(tool_name, action, **arguments)
            return {"status": "success", "result": str(res)}

        return {"status": "error", "message": f"Unknown MCP tool: {tool_name}"}
