#!/usr/bin/env python3
"""Phase 2 entry point: clean and enrich the raw source data.

Applies every cleaning rule, asserts that no rows were lost, and writes:

``data/interim/*_clean.csv``
    Cleaned, typed and enriched tables ready for feature engineering.

``reports/cleaning/transformation_audit.csv``
    Machine-readable log of every rule applied.

``reports/cleaning/transformation_audit.md``
    Human-readable audit trail reviewed as the Step 2 deliverable.

Usage
-----
    PYTHONPATH=src python3 scripts/02_clean_data.py [--quiet]
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.cleaning.pipeline import run_cleaning_pipeline, write_cleaned_datasets
from freshiq.config.paths import PATHS
from freshiq.ingestion.loader import load_raw_datasets
from freshiq.reporting.cleaning_report import render_cleaning_report
from freshiq.utils.logging_utils import configure_logging, get_logger

logger = get_logger("scripts.clean_data")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress INFO logging on the console (the run log still records it).",
    )
    return parser.parse_args()


def main() -> int:
    """Execute the cleaning pipeline. Returns a POSIX exit code."""
    args = parse_args()
    log_path = configure_logging(
        level=logging.WARNING if args.quiet else logging.INFO,
        run_name="clean_data",
    )
    logger.info("=" * 78)
    logger.info("FreshIQ | Phase 2 | Cleaning & transformation")
    logger.info("=" * 78)

    PATHS.ensure_directories()

    try:
        raw = load_raw_datasets()
    except FileNotFoundError as exc:
        logger.error("Cannot clean: %s", exc)
        return 1

    try:
        cleaned = run_cleaning_pipeline(raw)
    except ValueError as exc:
        # Raised when a post-condition fails: rows lost, a date unparsed, a
        # category unmapped, or a denormalised column that has started to drift.
        # Each is a real problem that must be fixed rather than worked around.
        logger.error("Cleaning aborted: %s", exc)
        return 2

    write_cleaned_datasets(cleaned)

    report = render_cleaning_report(cleaned.log, cleaned.row_counts)
    report_path = PATHS.reports / "cleaning" / "transformation_audit.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    logger.info("Wrote %s", report_path.name)

    logger.info("-" * 78)
    logger.info(
        "Applied %d rules | %d row-level modifications | %d rules found nothing",
        cleaned.log.rules_applied,
        cleaned.log.rows_modified,
        len(cleaned.log.no_op_rules),
    )
    logger.info("Row counts preserved: %s", cleaned.row_counts)
    logger.info(
        "Flagged: %d post-expiry orders | %d dead-stock batches | "
        "%d inactive suppliers | %d dormant customers",
        int(cleaned.claims["Is_Post_Expiry_Order"].sum()),
        int(cleaned.food_listings["Is_Dead_Stock"].sum()),
        int(cleaned.providers["Is_Inactive_Supplier"].sum()),
        int(cleaned.receivers["Is_Dormant_Customer"].sum()),
    )
    if log_path:
        logger.info("Run log: %s", log_path)
    logger.info("Phase 2 cleaning complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
