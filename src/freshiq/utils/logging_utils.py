"""Structured logging for the FreshIQ pipeline.

A single configuration entry point (:func:`configure_logging`) writes to both
the console and a timestamped run log, so that every pipeline execution leaves
an auditable trail. Modules obtain their logger via :func:`get_logger` and never
configure handlers themselves.
"""

from __future__ import annotations

import logging
import sys
from datetime import datetime
from pathlib import Path

from freshiq.config.paths import PATHS

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-28s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

_configured = False


def configure_logging(
    level: int = logging.INFO,
    log_to_file: bool = True,
    run_name: str = "freshiq",
) -> Path | None:
    """Configure root logging once per process.

    Parameters
    ----------
    level:
        Minimum level emitted to the console.
    log_to_file:
        When ``True``, additionally write a DEBUG-level log to ``logs/``.
    run_name:
        Prefix for the log file name.

    Returns
    -------
    Path | None
        The log file path, or ``None`` when file logging is disabled.

    Notes
    -----
    Idempotent: repeated calls are no-ops, which keeps notebooks and scripts
    from stacking duplicate handlers.

    """
    global _configured
    if _configured:
        return None

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)

    console = logging.StreamHandler(stream=sys.stdout)
    console.setLevel(level)
    console.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
    root.addHandler(console)

    log_path: Path | None = None
    if log_to_file:
        PATHS.logs.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = PATHS.logs / f"{run_name}_{stamp}.log"
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _DATE_FORMAT))
        root.addHandler(file_handler)

    _configured = True
    return log_path


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger.

    Always call with ``__name__`` so that log lines identify their origin.
    """
    return logging.getLogger(name)
