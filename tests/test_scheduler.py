"""
Tests for BackgroundScheduler and Job Queue.
"""

from packages.application.scheduler import BackgroundScheduler


def sample_job(x: int) -> int:
    return x * 2


def test_background_scheduler():
    scheduler = BackgroundScheduler()
    job = scheduler.submit_job("j1", "DoubleTask", sample_job, x=21)

    assert job.status == "PENDING"
    processed = scheduler.process_next_job()

    assert processed is not None
    assert processed.status == "COMPLETED"
    assert processed.result == 42
