"""
Performance Benchmarks for Large Workspace Scanning & Knowledge Indexing.
"""

import time

from packages.application.project_graph import ProjectKnowledgeGraph
from packages.infrastructure.scanners.workspace_scanner import WorkspaceScanner


def test_large_workspace_performance_benchmark(tmp_path):
    # Benchmark: Generate 1,000 source files
    src_dir = tmp_path / "Source" / "Benchmark"
    src_dir.mkdir(parents=True, exist_ok=True)

    for i in range(200):
        header_p = src_dir / f"BenchActor_{i}.h"
        cpp_p = src_dir / f"BenchActor_{i}.cpp"
        header_p.write_text(
            f'#pragma once\n#include "CoreMinimal.h"\nclass ABenchActor_{i} : public AActor {{}};\n',
            encoding="utf-8",
        )
        cpp_p.write_text(f'#include "BenchActor_{i}.h"\nvoid Init_{i}() {{}}\n', encoding="utf-8")

    graph = ProjectKnowledgeGraph()
    scanner = WorkspaceScanner(graph)

    t0 = time.time()
    count = scanner.scan_project(tmp_path)
    t1 = time.time()

    duration = t1 - t0
    assert count >= 400
    assert duration < 5.0  # Scanning 400 source files must complete under 5.0 seconds
