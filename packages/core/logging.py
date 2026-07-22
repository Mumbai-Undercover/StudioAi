"""
StudioAI Structured Logging Infrastructure using Loguru.
"""

import os
import sys
from pathlib import Path

from loguru import logger


def setup_logging(log_level: str | None = None, log_file: Path | str | None = None) -> None:
    """Configures structured logging for StudioAI."""
    level: str = log_level or os.getenv("STUDIO_LOG_LEVEL") or "INFO"
    level_str = level.upper()

    # Remove default handlers
    logger.remove()

    console_fmt = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level:7}</level> | "
        "<cyan>{name}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )

    # Console handler with Rich color formatting
    logger.add(
        sys.stderr,
        level=level_str,
        format=console_fmt,
        colorize=True,
    )

    # Optional file handler
    if log_file:
        file_path = Path(log_file)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        logger.add(
            file_path,
            level=level_str,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level:7} | {name}:{line} - {message}",
            rotation="10 MB",
            retention="7 days",
            enqueue=True,
        )


__all__ = ["logger", "setup_logging"]
