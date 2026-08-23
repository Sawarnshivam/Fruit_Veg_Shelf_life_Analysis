"""Thin, defensive IO helpers.

These wrappers exist so that every read/write in the project is logged, fails
with an actionable message, and applies consistent encoding and CSV conventions.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

_ENCODING = "utf-8"


def read_csv(path: Path, **kwargs: Any) -> pd.DataFrame:
    """Read a CSV into a DataFrame with all columns as raw strings by default.

    Reading raw is deliberate: type inference is a *cleaning* decision, and
    letting pandas guess at ingestion hides exactly the defects the profiling
    stage is meant to surface (mixed date formats, numeric-looking IDs,
    sentinel values).

    Raises
    ------
    FileNotFoundError
        If the source file is absent, with the resolved path in the message.

    """
    if not path.exists():
        raise FileNotFoundError(
            f"Expected source file not found: {path}. "
            "Place the four source CSVs in data/raw/ before running the pipeline."
        )

    kwargs.setdefault("dtype", str)
    kwargs.setdefault("keep_default_na", False)
    kwargs.setdefault("encoding", _ENCODING)

    frame = pd.read_csv(path, **kwargs)
    logger.info(
        "Read %s -> %d rows x %d cols", path.name, frame.shape[0], frame.shape[1]
    )
    return frame


def write_csv(frame: pd.DataFrame, path: Path, **kwargs: Any) -> Path:
    """Write a DataFrame to CSV, creating parent directories as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    kwargs.setdefault("index", False)
    kwargs.setdefault("encoding", _ENCODING)
    frame.to_csv(path, **kwargs)
    logger.info(
        "Wrote %s <- %d rows x %d cols", path.name, frame.shape[0], frame.shape[1]
    )
    return path


def write_json(payload: Any, path: Path, indent: int = 2) -> Path:
    """Serialise a payload to JSON, coercing non-native types to ``str``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding=_ENCODING) as handle:
        json.dump(payload, handle, indent=indent, default=str, ensure_ascii=False)
    logger.info("Wrote %s", path.name)
    return path
