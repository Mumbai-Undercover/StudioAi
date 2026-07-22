"""
StudioAI Project Knowledge Graph.
"""

from typing import Any


class GraphNode:
    def __init__(
        self,
        node_id: str,
        node_type: str,
        properties: dict[str, Any] | None = None,
    ) -> None:
        self.node_id = node_id
        self.node_type = (
            node_type  # Project, Feature, Task, Artifact, File, Class, Function, Decision
        )
        self.properties: dict[str, Any] = properties or {}


class GraphEdge:
    def __init__(self, source_id: str, target_id: str, relation: str) -> None:
        self.source_id = source_id
        self.target_id = target_id
        self.relation = relation  # INCLUDES, CONTAINS, INHERITS_FROM, DEPENDS_ON, PRODUCED, LOGGED


class ProjectKnowledgeGraph:
    """Project Knowledge Graph linking Projects -> Features -> Tasks -> Artifacts -> Files -> Classes -> Functions -> Decisions."""

    _instance: "ProjectKnowledgeGraph | None" = None

    def __init__(self) -> None:
        self._nodes: dict[str, GraphNode] = {}
        self._out_edges: dict[str, list[GraphEdge]] = {}
        self._in_edges: dict[str, list[GraphEdge]] = {}

    @classmethod
    def get_instance(cls) -> "ProjectKnowledgeGraph":
        if cls._instance is None:
            cls._instance = ProjectKnowledgeGraph()
        return cls._instance

    def add_node(
        self,
        node_id: str,
        node_type: str,
        properties: dict[str, Any] | None = None,
    ) -> GraphNode:
        """Add or update a graph node."""
        node = GraphNode(node_id, node_type, properties)
        self._nodes[node_id] = node
        if node_id not in self._out_edges:
            self._out_edges[node_id] = []
        if node_id not in self._in_edges:
            self._in_edges[node_id] = []
        return node

    def _infer_node_type(self, node_id: str) -> str:
        """Infer node type from ID prefix for auto-created edge nodes."""
        prefix_map = {
            "Module:": "Module",
            "Header:": "HeaderInclude",
            "File:": "File",
            "Class:": "Class",
            "Feature:": "Feature",
            "Task:": "Task",
            "Artifact:": "Artifact",
            "Decision:": "Decision",
            "Project:": "Project",
        }
        for prefix, ntype in prefix_map.items():
            if node_id.startswith(prefix):
                return ntype
        return "ExternalDependency"

    def add_edge(self, source_id: str, target_id: str, relation: str) -> None:
        """Add a directed edge between two graph nodes."""
        if source_id not in self._nodes:
            self.add_node(source_id, self._infer_node_type(source_id))
        if target_id not in self._nodes:
            self.add_node(target_id, self._infer_node_type(target_id))

        edge = GraphEdge(source_id, target_id, relation)
        self._out_edges[source_id].append(edge)
        self._in_edges[target_id].append(edge)

    def get_node(self, node_id: str) -> GraphNode | None:
        """Get node by ID."""
        return self._nodes.get(node_id)

    def get_dependents(self, symbol_name: str) -> list[dict[str, Any]]:
        """Finds all files, classes, or tasks that depend on or include symbol_name."""
        results: list[dict[str, Any]] = []
        target_id = symbol_name.lower()

        # Direct in-edges
        for _node_id, edges in self._in_edges.items():
            for e in edges:
                if e.target_id.lower() == target_id or target_id in e.target_id.lower():
                    source_node = self.get_node(e.source_id)
                    if source_node:
                        results.append(
                            {
                                "source_id": source_node.node_id,
                                "source_type": source_node.node_type,
                                "relation": e.relation,
                                "properties": source_node.properties,
                            }
                        )

        return results

    def query_nodes(self, node_type: str) -> list[GraphNode]:
        """Query all nodes of a specific type."""
        return [n for n in self._nodes.values() if n.node_type.lower() == node_type.lower()]

    def summary(self) -> dict[str, int]:
        """Returns node count summary by type."""
        counts: dict[str, int] = {}
        for n in self._nodes.values():
            counts[n.node_type] = counts.get(n.node_type, 0) + 1
        return counts
