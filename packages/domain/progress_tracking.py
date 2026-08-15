"""
Planned vs Verified progress — never confuse them.

PLANNED: what StudioAI has generated, scheduled, or staged.
VERIFIED: what Unreal ground truth confirms exists and works.

Only VERIFIED contributes to overall production progress.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class AssetProgress(BaseModel):
    name: str
    planned_pct: float = 0.0
    verified_pct: float = 0.0

    @property
    def gap(self) -> float:
        return max(0.0, self.planned_pct - self.verified_pct)

    @property
    def is_false_complete(self) -> bool:
        """True when StudioAI thinks done but Unreal disagrees."""
        return self.planned_pct >= 100 and self.verified_pct < 100


class ProgressSnapshot(BaseModel):
    overall_planned_pct: float = 0.0
    overall_verified_pct: float = 0.0
    assets: list[AssetProgress] = Field(default_factory=list)
    false_completions: list[str] = Field(default_factory=list)

    def summary(self) -> dict:
        return {
            "overall_planned_pct": round(self.overall_planned_pct, 1),
            "overall_verified_pct": round(self.overall_verified_pct, 1),
            "gap_pct": round(self.overall_planned_pct - self.overall_verified_pct, 1),
            "false_completions": self.false_completions,
            "rule": "Only VERIFIED progress counts toward production completion.",
        }


def compute_progress(planned_items: list[tuple[str, float, float]]) -> ProgressSnapshot:
    """
    Compute progress from (name, planned_pct, verified_pct) tuples.
    """
    assets = [AssetProgress(name=n, planned_pct=p, verified_pct=v) for n, p, v in planned_items]
    false = [a.name for a in assets if a.is_false_complete]

    if not assets:
        return ProgressSnapshot()

    return ProgressSnapshot(
        overall_planned_pct=sum(a.planned_pct for a in assets) / len(assets),
        overall_verified_pct=sum(a.verified_pct for a in assets) / len(assets),
        assets=assets,
        false_completions=false,
    )
