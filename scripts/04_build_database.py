#!/usr/bin/env python3
"""Phase 4 entry point: build the analytical database.

Runs the full pipeline and materialises the star schema into ``data/freshiq.db``.

Usage
-----
    PYTHONPATH=src python3 scripts/04_build_database.py [--quiet]
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.cleaning.pipeline import run_cleaning_pipeline
from freshiq.config.paths import PATHS
from freshiq.database.builder import build_database
from freshiq.features.pipeline import run_feature_pipeline
from freshiq.ingestion.loader import load_raw_datasets
from freshiq.utils.logging_utils import configure_logging, get_logger

logger = get_logger("scripts.build_database")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet", action="store_true", help="Suppress INFO logging.")
    return parser.parse_args()


def main() -> int:
    """Build the database. Returns a POSIX exit code."""
    args = parse_args()
    configure_logging(
        level=logging.WARNING if args.quiet else logging.INFO,
        run_name="build_database",
    )
    logger.info("=" * 78)
    logger.info("FreshIQ | Phase 4 | Building analytical database")
    logger.info("=" * 78)

    PATHS.ensure_directories()

    try:
        cleaned = run_cleaning_pipeline(load_raw_datasets())
        features = run_feature_pipeline(cleaned)
        path, counts = build_database(features)
    except (FileNotFoundError, ValueError) as exc:
        logger.error("Database build failed: %s", exc)
        return 1

    logger.info("-" * 78)
    logger.info("Database ready: %s (%.1f KB)", path, path.stat().st_size / 1024)
    for table, count in counts.items():
        logger.info("  %-24s %6d rows", table, count)
    logger.info("Phase 4 complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
