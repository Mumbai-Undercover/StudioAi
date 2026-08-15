"""
Production Roadmap — canonical 14-phase AAA game production backbone.

Wraps existing phase_manager when available; does not replace it.
Persists state to .studioai/production_roadmap.json
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

ROADMAP_STORE = Path(".studioai/production_roadmap.json")


class PhaseApprovalStatus(StrEnum):
    LOCKED = "LOCKED"
    ACTIVE = "ACTIVE"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    BLOCKED = "BLOCKED"


class RoadmapPhase(BaseModel):
    """Single master production phase with full AAA metadata."""

    phase_id: int
    phase_code: str
    name: str
    purpose: str = ""
    deliverables: list[str] = Field(default_factory=list)
    tasks: list[str] = Field(default_factory=list)
    dependencies: list[int] = Field(default_factory=list)  # phase_ids
    assets: list[str] = Field(default_factory=list)
    features: list[str] = Field(default_factory=list)
    documentation: list[str] = Field(default_factory=list)
    tests: list[str] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    estimated_hours: float = 0.0
    actual_hours: float = 0.0
    storage_gb: float = 0.0
    completion_pct: float = 0.0
    verified_completion_pct: float = 0.0
    exit_criteria: list[str] = Field(default_factory=list)
    approval_status: PhaseApprovalStatus = PhaseApprovalStatus.LOCKED
    milestone: str = ""

    def can_complete(self) -> bool:
        """Phase gate: cannot complete unless exit criteria met."""
        if self.approval_status == PhaseApprovalStatus.BLOCKED:
            return False
        if self.blockers:
            return False
        return self.verified_completion_pct >= 100.0 or (
            self.completion_pct >= 100.0 and not self.exit_criteria
        )

    def summary(self) -> dict[str, Any]:
        return {
            "phase_id": self.phase_id,
            "phase_code": self.phase_code,
            "name": self.name,
            "completion_pct": self.completion_pct,
            "verified_completion_pct": self.verified_completion_pct,
            "approval_status": self.approval_status.value,
            "blockers": self.blockers,
            "can_complete": self.can_complete(),
        }


# ── 14 Master Production Phases ───────────────────────────────────────────

MASTER_PHASES: list[dict[str, Any]] = [
    {
        "phase_id": 1, "phase_code": "01_CONCEPT", "name": "01 Concept",
        "purpose": "Define game vision, core fantasy, and feasibility.",
        "deliverables": ["Vision doc", "Core loop diagram", "Art direction brief"],
        "exit_criteria": ["Vision approved", "Scope defined"],
        "estimated_hours": 80, "storage_gb": 0.5,
    },
    {
        "phase_id": 2, "phase_code": "02_MARKET", "name": "02 Market / Product Definition",
        "purpose": "Validate market fit, audience, and product positioning.",
        "deliverables": ["Market analysis", "Competitive review", "Product definition"],
        "dependencies": [1],
        "exit_criteria": ["Target audience defined", "USP documented"],
        "estimated_hours": 60, "storage_gb": 0.3,
    },
    {
        "phase_id": 3, "phase_code": "03_PRE_PROD", "name": "03 Pre-Production",
        "purpose": "Establish team, tools, budget, and production plan.",
        "deliverables": ["Production plan", "Tool chain setup", "Budget estimate"],
        "dependencies": [2],
        "exit_criteria": ["Pipeline tools registered", "Team roles assigned"],
        "estimated_hours": 120, "storage_gb": 1.0,
    },
    {
        "phase_id": 4, "phase_code": "04_GDD", "name": "04 Game Design & Documentation",
        "purpose": "Complete GDD, systems design, and narrative framework.",
        "deliverables": ["GDD", "Systems bible", "Mission design doc"],
        "dependencies": [3],
        "features": ["Mission System", "Police Pursuit", "Wanted System"],
        "exit_criteria": ["GDD signed off", "All core systems specified"],
        "estimated_hours": 200, "storage_gb": 2.0,
    },
    {
        "phase_id": 5, "phase_code": "05_PIPELINE", "name": "05 Technical / Art / Pipeline Planning",
        "purpose": "Define tech art pipeline, DCC integrations, and UE5 architecture.",
        "deliverables": ["TDD", "Art pipeline doc", "ADL specifications"],
        "dependencies": [4],
        "exit_criteria": ["Pipeline adapters configured", "UE5 project registered"],
        "estimated_hours": 100, "storage_gb": 1.5,
    },
    {
        "phase_id": 6, "phase_code": "06_PROTO", "name": "06 Prototyping",
        "purpose": "Validate core mechanics in-engine with greybox assets.",
        "deliverables": ["Movement prototype", "Combat prototype", "Vehicle prototype"],
        "dependencies": [5],
        "exit_criteria": ["Core loop playable in prototype map"],
        "estimated_hours": 160, "storage_gb": 5.0,
    },
    {
        "phase_id": 7, "phase_code": "07_VERTICAL_SLICE", "name": "07 Vertical Slice",
        "purpose": "Deliver Colaba Vertical Slice — first playable polished section.",
        "milestone": "COLABA VERTICAL SLICE",
        "deliverables": ["Colaba district", "Police pursuit", "Player character", "Mission flow"],
        "dependencies": [6],
        "features": ["Colaba World", "Police Pursuit", "Player Character", "Save/Load"],
        "assets": ["L_Colaba_Main", "BP_PoliceOfficer", "BP_PoliceCar"],
        "tests": ["Pursuit automation test", "Mission completion test"],
        "exit_criteria": ["Colaba slice passes production gate", "All slice features verified in Unreal"],
        "estimated_hours": 400, "storage_gb": 25.0,
        "approval_status": "ACTIVE",
        "completion_pct": 15.0,
        "verified_completion_pct": 0.0,
    },
    {
        "phase_id": 8, "phase_code": "08_FULL_PROD", "name": "08 Full Production",
        "purpose": "Scale content production across remaining MMR districts.",
        "dependencies": [7],
        "exit_criteria": ["Vertical slice gate passed"],
        "estimated_hours": 2000, "storage_gb": 200.0,
    },
    {
        "phase_id": 9, "phase_code": "09_INTEGRATION", "name": "09 Content Integration",
        "purpose": "Integrate all district content into cohesive world.",
        "dependencies": [8],
        "estimated_hours": 300, "storage_gb": 50.0,
    },
    {
        "phase_id": 10, "phase_code": "10_ALPHA", "name": "10 Alpha",
        "purpose": "Feature-complete alpha with all systems integrated.",
        "dependencies": [9],
        "tests": ["Full regression suite"],
        "estimated_hours": 200, "storage_gb": 30.0,
    },
    {
        "phase_id": 11, "phase_code": "11_BETA", "name": "11 Beta",
        "purpose": "Polish, balance, and external playtesting.",
        "dependencies": [10],
        "estimated_hours": 150, "storage_gb": 20.0,
    },
    {
        "phase_id": 12, "phase_code": "12_RC", "name": "12 Release Candidate",
        "purpose": "Final bug fixing and certification prep.",
        "dependencies": [11],
        "estimated_hours": 100, "storage_gb": 15.0,
    },
    {
        "phase_id": 13, "phase_code": "13_LAUNCH", "name": "13 Launch",
        "purpose": "Ship Mumbai Undercover.",
        "dependencies": [12],
        "estimated_hours": 40, "storage_gb": 5.0,
    },
    {
        "phase_id": 14, "phase_code": "14_POST_LAUNCH", "name": "14 Post-Launch / Live Service",
        "purpose": "Live ops, DLC, and community support.",
        "dependencies": [13],
        "estimated_hours": 9999, "storage_gb": 100.0,
    },
]


class ProductionRoadmap:
    """
    Backbone of the Production OS.
    Loads/saves phase state; integrates with existing phase managers when present.
    """

    def __init__(self, store_path: Path | str = ROADMAP_STORE) -> None:
        self.store_path = Path(store_path)
        self.phases: list[RoadmapPhase] = []
        self._load_or_init()

    def _load_or_init(self) -> None:
        if self.store_path.exists():
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
            self.phases = [RoadmapPhase(**p) for p in data.get("phases", [])]
            if len(self.phases) == 14:
                return
        self._init_from_master()
        self._sync_legacy_phase_manager()
        self.save()

    def _init_from_master(self) -> None:
        self.phases = []
        for spec in MASTER_PHASES:
            status = spec.get("approval_status", "LOCKED")
            if isinstance(status, str):
                status = PhaseApprovalStatus(status) if status in PhaseApprovalStatus.__members__ else PhaseApprovalStatus.LOCKED
            phase = RoadmapPhase(
                approval_status=status,
                **{k: v for k, v in spec.items() if k != "approval_status"},
            )
            self.phases.append(phase)

    def _sync_legacy_phase_manager(self) -> None:
        """Pull completion data from existing phase_manager if available."""
        try:
            from packages.domain.phase_manager import PhaseGateManager as LegacyPGM  # type: ignore

            legacy = LegacyPGM()
            for rp in self.phases:
                for lp in legacy.phases:
                    if lp.phase_code == rp.phase_code or lp.phase_id == rp.phase_id:
                        rp.completion_pct = getattr(lp, "completion_pct", rp.completion_pct)
                        if lp.status == "ACTIVE":
                            rp.approval_status = PhaseApprovalStatus.ACTIVE
                        elif lp.status == "COMPLETED":
                            rp.approval_status = PhaseApprovalStatus.APPROVED
        except (ImportError, AttributeError):
            pass

    def save(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"phases": [p.model_dump() for p in self.phases], "updated_at": datetime.now(UTC).isoformat()}
        self.store_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    def get_phase(self, phase_id: int) -> RoadmapPhase | None:
        for p in self.phases:
            if p.phase_id == phase_id:
                return p
        return None

    def get_active_phase(self) -> RoadmapPhase:
        for p in self.phases:
            if p.approval_status == PhaseApprovalStatus.ACTIVE:
                return p
        # Default to vertical slice
        return self.get_phase(7) or self.phases[0]

    def approve_phase(self, phase_id: int) -> RoadmapPhase:
        phase = self.get_phase(phase_id)
        if phase is None:
            raise ValueError(f"Phase {phase_id} not found")
        if not phase.can_complete():
            raise ValueError(f"Phase {phase_id} exit criteria not satisfied: blockers={phase.blockers}")
        phase.approval_status = PhaseApprovalStatus.APPROVED
        # Activate next phase
        nxt = self.get_phase(phase_id + 1)
        if nxt and nxt.approval_status == PhaseApprovalStatus.LOCKED:
            nxt.approval_status = PhaseApprovalStatus.ACTIVE
        self.save()
        return phase

    def update_verified_progress(self, phase_id: int, verified_pct: float) -> None:
        phase = self.get_phase(phase_id)
        if phase:
            phase.verified_completion_pct = verified_pct
            self.save()

    def overview(self) -> dict[str, Any]:
        active = self.get_active_phase()
        return {
            "total_phases": len(self.phases),
            "active_phase": active.summary(),
            "phases": [p.summary() for p in self.phases],
        }
