"""
StudioAI Production Flow — canonical hierarchy from Command Center to Live Service.

STUDIOAI → Command Center → Production Roadmap → Current Phase
  → Design / Tech / Art (parallel) → Prototype → Vertical Slice
  → Full Production → Integration → Alpha → Beta → RC → Launch → Live Service
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class FlowNodeType(StrEnum):
    ROOT = "ROOT"
    NAV = "NAV"
    PHASE = "PHASE"
    TRACK = "TRACK"
    MILESTONE = "MILESTONE"


class FlowNode(BaseModel):
    id: str
    label: str
    node_type: FlowNodeType
    phase_id: int | None = None
    phase_code: str = ""
    nav_target: str = ""  # dashboard view id
    children: list[str] = Field(default_factory=list)
    parallel_group: str = ""  # design/tech/art merge into prototype


# Canonical production flow graph
PRODUCTION_FLOW_NODES: dict[str, FlowNode] = {
    "studioai": FlowNode(
        id="studioai", label="STUDIOAI", node_type=FlowNodeType.ROOT, children=["command-center"],
    ),
    "command-center": FlowNode(
        id="command-center", label="COMMAND CENTER", node_type=FlowNodeType.NAV,
        nav_target="command-center", children=["production-roadmap"],
    ),
    "production-roadmap": FlowNode(
        id="production-roadmap", label="PRODUCTION ROADMAP", node_type=FlowNodeType.NAV,
        nav_target="roadmap", children=["current-phase"],
    ),
    "current-phase": FlowNode(
        id="current-phase", label="CURRENT PHASE", node_type=FlowNodeType.NAV,
        nav_target="current-phase", children=["design", "tech", "art"],
    ),
    "design": FlowNode(
        id="design", label="DESIGN", node_type=FlowNodeType.TRACK,
        phase_id=4, phase_code="04_GDD", nav_target="documentation",
        parallel_group="pre-prod", children=["prototype"],
    ),
    "tech": FlowNode(
        id="tech", label="TECH", node_type=FlowNodeType.TRACK,
        phase_id=5, phase_code="05_PIPELINE", nav_target="pipeline",
        parallel_group="pre-prod", children=["prototype"],
    ),
    "art": FlowNode(
        id="art", label="ART", node_type=FlowNodeType.TRACK,
        phase_id=5, phase_code="05_PIPELINE", nav_target="assets",
        parallel_group="pre-prod", children=["prototype"],
    ),
    "prototype": FlowNode(
        id="prototype", label="PROTOTYPE", node_type=FlowNodeType.PHASE,
        phase_id=6, phase_code="06_PROTO", nav_target="features", children=["vertical-slice"],
    ),
    "vertical-slice": FlowNode(
        id="vertical-slice", label="VERTICAL SLICE", node_type=FlowNodeType.MILESTONE,
        phase_id=7, phase_code="07_VERTICAL_SLICE", nav_target="assets",
        children=["full-production"],
    ),
    "full-production": FlowNode(
        id="full-production", label="FULL PRODUCTION", node_type=FlowNodeType.PHASE,
        phase_id=8, phase_code="08_FULL_PROD", nav_target="features", children=["integration"],
    ),
    "integration": FlowNode(
        id="integration", label="INTEGRATION", node_type=FlowNodeType.PHASE,
        phase_id=9, phase_code="09_INTEGRATION", nav_target="unreal", children=["alpha"],
    ),
    "alpha": FlowNode(
        id="alpha", label="ALPHA", node_type=FlowNodeType.PHASE,
        phase_id=10, phase_code="10_ALPHA", nav_target="qa", children=["beta"],
    ),
    "beta": FlowNode(
        id="beta", label="BETA", node_type=FlowNodeType.PHASE,
        phase_id=11, phase_code="11_BETA", nav_target="qa", children=["release-candidate"],
    ),
    "release-candidate": FlowNode(
        id="release-candidate", label="RELEASE CANDIDATE", node_type=FlowNodeType.PHASE,
        phase_id=12, phase_code="12_RC", nav_target="qa", children=["launch"],
    ),
    "launch": FlowNode(
        id="launch", label="LAUNCH", node_type=FlowNodeType.PHASE,
        phase_id=13, phase_code="13_LAUNCH", nav_target="reports", children=["live-service"],
    ),
    "live-service": FlowNode(
        id="live-service", label="LIVE SERVICE", node_type=FlowNodeType.PHASE,
        phase_id=14, phase_code="14_POST_LAUNCH", nav_target="reports", children=[],
    ),
}


def get_production_flow(active_phase_id: int = 7) -> dict[str, Any]:
    """Return flow graph with active node highlighting for UI."""
    nodes = []
    for node_id, node in PRODUCTION_FLOW_NODES.items():
        is_active = node.phase_id == active_phase_id if node.phase_id else False
        is_current_nav = node_id == "vertical-slice" and active_phase_id == 7
        if node_id == "current-phase" and active_phase_id <= 6:
            is_active = True
        nodes.append({
            **node.model_dump(),
            "is_active": is_active or is_current_nav,
            "is_complete": (node.phase_id or 99) < active_phase_id,
        })

    return {
        "root": "studioai",
        "active_phase_id": active_phase_id,
        "nodes": nodes,
        "parallel_tracks": ["design", "tech", "art"],
        "milestone": "vertical-slice" if active_phase_id == 7 else None,
    }


def resolve_active_flow_node(phase_id: int) -> str:
    """Map phase_id to the active node in the flow diagram."""
    mapping = {
        1: "current-phase", 2: "current-phase", 3: "current-phase",
        4: "design", 5: "tech", 6: "prototype", 7: "vertical-slice",
        8: "full-production", 9: "integration", 10: "alpha",
        11: "beta", 12: "release-candidate", 13: "launch", 14: "live-service",
    }
    return mapping.get(phase_id, "current-phase")


def get_complete_workflow(active_phase_id: int = 7) -> dict[str, Any]:
    """Return both production hierarchy and per-feature pipeline."""
    from packages.domain.feature_workflow import get_feature_workflow

    flow = get_production_flow(active_phase_id)
    flow["active_node_id"] = resolve_active_flow_node(active_phase_id)
    return {
        "title": "COMPLETE STUDIOAI WORKFLOW",
        "production_hierarchy": {
            "title": "Production Hierarchy",
            "description": (
                "StudioAI → Command Center → Roadmap → Phase → Design/Tech/Art → "
                "Prototype → Vertical Slice → Full Production → … → Live Service"
            ),
            **flow,
        },
        "feature_pipeline": get_feature_workflow(),
    }
