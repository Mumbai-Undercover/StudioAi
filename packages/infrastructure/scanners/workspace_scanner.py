"""
StudioAI Workspace Graph Scanner.
"""

import re
from pathlib import Path

from loguru import logger

from packages.application.project_graph import ProjectKnowledgeGraph


class WorkspaceScanner:
    """Scans repository workspace source files (C++, Python), building an architectural ProjectKnowledgeGraph."""

    def __init__(self, graph: ProjectKnowledgeGraph | None = None) -> None:
        self.graph = graph or ProjectKnowledgeGraph.get_instance()

    def scan_project(self, root_dir: Path | str = ".") -> int:
        """Scan workspace C++ and Python files, extract classes, functions, and include/import edges."""
        root_path = Path(root_dir).resolve()
        if not root_path.exists():
            logger.warning(f"WorkspaceScanner root path does not exist: {root_path}")
            return 0

        scanned_count = 0
        self.graph.add_node("Project_Root", "Project", {"path": str(root_path)})

        for file_p in root_path.rglob("*"):
            if (
                file_p.is_file()
                and file_p.suffix in (".h", ".hpp", ".cpp", ".py")
                and not any(p.startswith(".") for p in file_p.parts)
            ):
                try:
                    rel_path = str(file_p.relative_to(root_path))
                    self._parse_file(file_p, rel_path)
                    scanned_count += 1
                except Exception as e:
                    logger.warning(f"WorkspaceScanner failed parsing {file_p}: {e}")

        logger.info(f"WorkspaceScanner scanned {scanned_count} files into ProjectKnowledgeGraph.")
        return scanned_count

    def _parse_file(self, file_path: Path, rel_path: str) -> None:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        file_node_id = f"File:{rel_path}"
        self.graph.add_node(file_node_id, "File", {"path": rel_path, "extension": file_path.suffix})
        self.graph.add_edge("Project_Root", file_node_id, "INCLUDES")

        suffix = file_path.suffix.lower()

        # Parse C++ / Header files
        if suffix in (".h", ".hpp", ".cpp"):
            # Header includes
            includes = re.findall(r'#include\s+["<]([^">]+)[">]', content)
            for inc in includes:
                inc_node_id = f"Header:{inc}"
                self.graph.add_node(inc_node_id, "HeaderInclude", {"name": inc})
                self.graph.add_edge(file_node_id, inc_node_id, "DEPENDS_ON")

            # C++ Class declarations & inheritance
            cpp_classes = re.findall(
                r"class\s+([A-Za-z0-9_]+)(?:\s*:\s*public\s+([A-Za-z0-9_]+))?", content
            )
            for cls_name, parent_cls in cpp_classes:
                cls_node_id = f"Class:{cls_name}"
                self.graph.add_node(cls_node_id, "Class", {"name": cls_name, "file": rel_path})
                self.graph.add_edge(file_node_id, cls_node_id, "CONTAINS")
                if parent_cls:
                    parent_node_id = f"Class:{parent_cls}"
                    self.graph.add_node(parent_node_id, "Class", {"name": parent_cls})
                    self.graph.add_edge(cls_node_id, parent_node_id, "INHERITS_FROM")

        # Parse Python files
        elif suffix == ".py":
            imports = re.findall(r"(?:from\s+([\w\.]+)\s+import|import\s+([\w\.]+))", content)
            for imp1, imp2 in imports:
                imp = imp1 or imp2
                if imp:
                    imp_node_id = f"Module:{imp}"
                    self.graph.add_node(imp_node_id, "Module", {"name": imp})
                    self.graph.add_edge(file_node_id, imp_node_id, "DEPENDS_ON")

            py_classes = re.findall(r"class\s+([A-Za-z0-9_]+)(?:\(([^)]+)\))?:", content)
            for cls_name, parent_cls in py_classes:
                cls_node_id = f"Class:{cls_name}"
                self.graph.add_node(cls_node_id, "Class", {"name": cls_name, "file": rel_path})
                self.graph.add_edge(file_node_id, cls_node_id, "CONTAINS")
                if parent_cls:
                    parent_name = parent_cls.strip()
                    parent_node_id = f"Class:{parent_name}"
                    self.graph.add_node(parent_node_id, "Class", {"name": parent_name})
                    self.graph.add_edge(cls_node_id, parent_node_id, "INHERITS_FROM")
