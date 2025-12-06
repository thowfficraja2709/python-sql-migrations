from __future__ import annotations

import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Optional


LOG_DIR = Path.cwd() / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_DATEFMT = "%Y-%m-%d %I:%M:%S %p"

DEFAULT_BACKUP_DAYS = 7
DEFAULT_ROTATE_WHEN = "D"          # daily
DEFAULT_ROTATE_INTERVAL = 1        # every 1 day


def _build_rotating_file_handler(
    log_file: Path,
    formatter: logging.Formatter,
    when: str = DEFAULT_ROTATE_WHEN,
    interval: int = DEFAULT_ROTATE_INTERVAL,
    backup_count: int = DEFAULT_BACKUP_DAYS,
) -> TimedRotatingFileHandler:
    """Create a TimedRotatingFileHandler with sane defaults."""
    handler = TimedRotatingFileHandler(
        filename=str(log_file),
        when=when,
        interval=interval,
        backupCount=backup_count,
        encoding="utf-8",
    )
    handler.setFormatter(formatter)
    return handler


def _get_or_create_logger(
    name: str,
    level: int,
    file_handler: logging.Handler,
    extra_handler: Optional[logging.Handler] = None,
) -> logging.Logger:
    """
    Central place to configure and cache a named logger.

    Idempotent: calling it multiple times returns the same configured logger.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        # Already configured; just return it
        return logger

    logger.setLevel(level)
    logger.addHandler(file_handler)

    if extra_handler is not None:
        logger.addHandler(extra_handler)

    logger.propagate = False
    return logger


# Shared formatter instance
_formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATEFMT)


def get_migration_logger() -> logging.Logger:
    """Migration logger with file + console output."""
    file_handler = _build_rotating_file_handler(
        LOG_DIR / "migration.log",
        _formatter,
    )

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(_formatter)

    return _get_or_create_logger(
        name="migration-logger",
        level=logging.INFO,
        file_handler=file_handler,
        extra_handler=console_handler,
    )


def get_migration_logger_file_only() -> logging.Logger:
    """Migration logger that writes only to file."""
    file_handler = _build_rotating_file_handler(
        LOG_DIR / "migration.log",
        _formatter,
    )

    return _get_or_create_logger(
        name="migration-logger-file-only",
        level=logging.INFO,
        file_handler=file_handler,
        extra_handler=None,
    )
