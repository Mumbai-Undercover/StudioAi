"""
Tests for StudioAI Logging Setup.
"""

from packages.core.logging import logger, setup_logging


def test_setup_logging(tmp_path):
    log_file = tmp_path / "test.log"
    setup_logging(log_level="DEBUG", log_file=log_file)
    logger.debug("Test log message")
    logger.complete()  # Wait for loguru async enqueue write

    assert log_file.exists()
    content = log_file.read_text(encoding="utf-8")
    assert "Test log message" in content
    logger.remove()  # Clean up handlers
