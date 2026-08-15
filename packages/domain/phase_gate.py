"""
Phase Gate system — mandatory gate states and exit criteria evaluation.

A phase must NOT auto-complete. Gate = NOT READY until exit criteria satisfied.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class GateStatus(StrEnum):
    LOCKED = "LOCKED"
    READY = "READY"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    READY_FOR_REVIEW = "READY FOR REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETE = "COMPLETE"


class ExitCriterion(BaseModel):
    name: str
    required_pct: float = 100.0
    actual_pct: float = 0.0
    verified: bool = False

    @property
    def satisfied(self) -> bool:
        return self.actual_pct >= self.required_pct


class PhaseGateEvaluation(BaseModel):
    phase_id: int
    phase_name: str
    gate_status: GateStatus
    exit_criteria: list[ExitCriterion] = Field(default_factory=list)
    blockers: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    is_ready: bool = False
    planned_completion_pct: float = 0.0
    verified_completion_pct: float = 0.0

    def summary(self) -> dict[str, Any]:
        return {
            "phase_id": self.phase_id,
            "phase_name": self.phase_name,
            "gate_status": self.gate_status.value,
            "is_ready": self.is_ready,
            "planned_completion_pct": self.planned_completion_pct,
            "verified_completion_pct": self.verified_completion_pct,
            "exit_criteria": [c.model_dump() for c in self.exit_criteria],
            "blockers": self.blockers,
            "risks": self.risks,
        }


# Vertical Slice gate thresholds (spec section 4)
VERTICAL_SLICE_CRITERIA: list[dict[str, Any]] = [
    {"name": "Gameplay", "required_pct": 90.0},
    {"name": "World", "required_pct": 80.0},
    {"name": "AI", "required_pct": 80.0},
    {"name": "Assets", "required_pct": 90.0},
    {"name": "UI", "required_pct": 90.0},
    {"name": "Audio", "required_pct": 70.0},
    {"name": "QA", "required_pct": 80.0},
]


class PhaseGateEvaluator:
    """Evaluates phase gates against real verified progress."""

    def evaluate_vertical_slice(
        self,
        category_progress: dict[str, float],
        blockers: list[str] | None = None,
    ) -> PhaseGateEvaluation:
        criteria: list[ExitCriterion] = []
        for spec in VERTICAL_SLICE_CRITERIA:
            actual = category_progress.get(spec["name"], 0.0)
            criteria.append(ExitCriterion(
                name=spec["name"],
                required_pct=spec["required_pct"],
                actual_pct=actual,
                verified=actual >= spec["required_pct"],
            ))

        all_met = all(c.satisfied for c in criteria)
        verified_avg = sum(c.actual_pct for c in criteria) / len(criteria) if criteria else 0.0

        if blockers:
            status = GateStatus.BLOCKED
        elif all_met:
            status = GateStatus.READY_FOR_REVIEW
        elif verified_avg > 0:
            status = GateStatus.IN_PROGRESS
        else:
            status = GateStatus.READY

        risks = []
        for c in criteria:
            if not c.satisfied and c.actual_pct < c.required_pct * 0.5:
                risks.append(f"{c.name} critically behind ({c.actual_pct:.0f}% / {c.required_pct:.0f}%)")

        return PhaseGateEvaluation(
            phase_id=7,
            phase_name="07 Vertical Slice",
            gate_status=status,
            exit_criteria=criteria,
            blockers=blockers or [],
            risks=risks,
            is_ready=all_met and not blockers,
            planned_completion_pct=min(100.0, verified_avg * 1.2),  # planned often ahead of verified
            verified_completion_pct=verified_avg,
        )

    def evaluate_phase(self, phase_id: int, verified_pct: float, blockers: list[str] | None = None) -> PhaseGateEvaluation:
        if phase_id == 7:
            # Map slice progress to categories (approximation from overall)
            return self.evaluate_vertical_slice({
                "Gameplay": verified_pct,
                "World": verified_pct * 0.9,
                "AI": verified_pct * 0.85,
                "Assets": verified_pct,
                "UI": verified_pct * 0.8,
                "Audio": verified_pct * 0.6,
                "QA": verified_pct * 0.7,
            }, blockers)

        if blockers:
            status = GateStatus.BLOCKED
        elif verified_pct >= 100:
            status = GateStatus.COMPLETE
        elif verified_pct >= 80:
            status = GateStatus.READY_FOR_REVIEW
        elif verified_pct > 0:
            status = GateStatus.IN_PROGRESS
        else:
            status = GateStatus.READY

        return PhaseGateEvaluation(
            phase_id=phase_id,
            phase_name=f"Phase {phase_id}",
            gate_status=status,
            is_ready=verified_pct >= 100 and not blockers,
            verified_completion_pct=verified_pct,
            planned_completion_pct=min(100.0, verified_pct * 1.15),
            blockers=blockers or [],
        )
