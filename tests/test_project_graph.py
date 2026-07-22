"""
Tests for Project Knowledge Graph and Workspace Scanner.
"""

from packages.application.project_graph import ProjectKnowledgeGraph
from packages.infrastructure.scanners.workspace_scanner import WorkspaceScanner


def test_project_knowledge_graph(tmp_path):
    cpp_file = tmp_path / "PoliceAIController.cpp"
    cpp_file.write_text(
        '#include "PoliceAIController.h"\nclass APoliceAIController : public AAIController {};\n'
    )

    graph = ProjectKnowledgeGraph()
    scanner = WorkspaceScanner(graph)

    scanner.scan_project(tmp_path)

    summary = graph.summary()
    assert summary.get("File", 0) >= 1
    assert summary.get("Class", 0) >= 1

    dependents = graph.get_dependents("AAIController")
    assert len(dependents) >= 1
