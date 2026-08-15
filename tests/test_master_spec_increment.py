"""Tests for master spec increment — phase gates, progress, activity, NL creator."""

import pytest

from packages.application.activity_log import ActivityLog, ActivityType
from packages.application.backup_manager import BackupManager
from packages.application.nl_game_creator import NLGameCreator
from packages.application.stage_report import StageReportGenerator
from packages.domain.colaba_playable import ColabaPlayableTracker
from packages.domain.phase_gate import GateStatus, PhaseGateEvaluator
from packages.domain.progress_tracking import compute_progress


class TestPhaseGate:
    def test_vertical_slice_not_ready_at_zero(self):
        gate = PhaseGateEvaluator().evaluate_vertical_slice({"Gameplay": 0})
        assert gate.is_ready is False
        assert gate.gate_status in (GateStatus.READY, GateStatus.IN_PROGRESS, GateStatus.BLOCKED)

    def test_vertical_slice_ready_at_thresholds(self):
        gate = PhaseGateEvaluator().evaluate_vertical_slice({
            "Gameplay": 95, "World": 85, "AI": 85, "Assets": 95,
            "UI": 95, "Audio": 75, "QA": 85,
        })
        assert gate.is_ready is True
        assert gate.gate_status == GateStatus.READY_FOR_REVIEW

    def test_blockers_force_blocked(self):
        gate = PhaseGateEvaluator().evaluate_vertical_slice(
            {"Gameplay": 100}, blockers=["Traffic AI incomplete"],
        )
        assert gate.gate_status == GateStatus.BLOCKED


class TestProgressTracking:
    def test_planned_vs_verified_gap(self):
        snap = compute_progress([
            ("Police Officer", 100, 62),
            ("Police Vehicle", 80, 40),
        ])
        assert snap.overall_planned_pct > snap.overall_verified_pct
        assert "Police Officer" in snap.false_completions


class TestActivityLog:
    def test_log_and_recent(self, tmp_path):
        log = ActivityLog(tmp_path / "activity.json")
        log.log("Test event", ActivityType.IMPORTING, asset_name="SM_Test")
        recent = log.recent(5)
        assert len(recent) == 1
        assert recent[0].message == "Test event"


class TestBackupManager:
    def test_create_checkpoint(self, tmp_path):
        bm = BackupManager(tmp_path / "backups")
        cp = bm.create_checkpoint("test")
        assert cp.exists()
        assert (cp / "backup_manifest.json").exists()


class TestColabaPlayable:
    def test_checklist_has_minimum_assets(self):
        tracker = ColabaPlayableTracker()
        summary = tracker.summary()
        assert summary["total_required"] >= 40
        assert summary["verified_pct"] == 0.0


class TestNLGameCreator:
    def test_analyze_request(self, tmp_path):
        creator = NLGameCreator(str(tmp_path))
        result = creator.create_from_request(
            "Create a criminal boss NPC with health, weapon hooks, patrol behavior",
            generate=False,
        )
        assert result.analysis.feature_name
        assert result.manifest_summary["total"] > 0
        assert result.status == "ANALYZED"


class TestStageReport:
    def test_generates_truth_report(self, tmp_path):
        report = StageReportGenerator(str(tmp_path)).generate()
        assert report.what_is_next
        assert "truth_statement" in report.to_dict()
