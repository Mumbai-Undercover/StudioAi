"""
StudioAI Centralized Tool Registry.
"""

from typing import Any

from loguru import logger

from packages.infrastructure.tools.base import BaseTool


class ToolRegistry:
    """Centralized Tool Registry for tool discovery, capability lookup, and execution."""

    _instance: "ToolRegistry | None" = None

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}
        self._capability_map: dict[str, list[str]] = {}

    @classmethod
    def get_instance(cls) -> "ToolRegistry":
        if cls._instance is None:
            cls._instance = ToolRegistry()
        return cls._instance

    def register_tool(self, tool: BaseTool, capabilities: list[str] | None = None) -> None:
        """Registers a tool instance and maps its capabilities."""
        name_key = tool.name.lower()
        self._tools[name_key] = tool
        caps = capabilities or [tool.name.lower()]

        for cap in caps:
            cap_key = cap.lower()
            if cap_key not in self._capability_map:
                self._capability_map[cap_key] = []
            if name_key not in self._capability_map[cap_key]:
                self._capability_map[cap_key].append(name_key)

        logger.info(f"ToolRegistry registered tool '{tool.name}' with capabilities: {caps}")

    def get_tool(self, name: str) -> BaseTool | None:
        """Retrieves a registered tool by name."""
        return self._tools.get(name.lower())

    def find_tools_by_capability(self, capability: str) -> list[BaseTool]:
        """Finds all registered tools that support a capability."""
        tool_names = self._capability_map.get(capability.lower(), [])
        return [self._tools[name] for name in tool_names if name in self._tools]

    def execute_action(self, tool_name: str, action: str, **kwargs: Any) -> Any:
        """Executes action on target tool."""
        tool = self.get_tool(tool_name)
        if not tool:
            raise KeyError(f"Tool '{tool_name}' is not registered in ToolRegistry.")
        return tool.execute(action, **kwargs)

    def list_tools(self) -> dict[str, BaseTool]:
        """Returns copy of registered tools dict."""
        return self._tools.copy()
