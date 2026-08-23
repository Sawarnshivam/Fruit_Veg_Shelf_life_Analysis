#!/usr/bin/env python3
"""Phase 5 entry point: execute and verify the SQL query library.

Runs every query in ``sql/queries/`` against ``data/freshiq.db`` and writes a
markdown catalogue with the business question, the SQL and a result preview.

Exits non-zero if any query fails, so broken SQL cannot ship unnoticed.

Usage
-----
    PYTHONPATH=src python3 scripts/05_run_sql_queries.py [--quiet]
"""

from __future__ import annotations

import argparse
import logging
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.config.paths import PATHS
from freshiq.database.builder import DATABASE_NAME
from freshiq.database.query_runner import run_all_queries
from freshiq.reporting.query_catalogue import render_query_catalogue
from freshiq.utils.logging_utils import configure_logging, get_logger

logger = get_logger("scripts.run_sql_queries")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet", action="store_true", help="Suppress INFO logging.")
    return parser.parse_args()


def main() -> int:
    """Run every query. Returns a POSIX exit code."""
    args = parse_args()
    configure_logging(
        level=logging.WARNING if args.quiet else logging.INFO,
        run_name="run_sql_queries",
    )
    logger.info("=" * 78)
    logger.info("FreshIQ | Phase 5 | SQL query library")
    logger.info("=" * 78)

    database = PATHS.data / DATABASE_NAME
    if not database.exists():
        logger.error(
            "Database not found at %s. Run scripts/04_build_database.py first.",
            database,
        )
        return 1

    connection = sqlite3.connect(database)
    try:
        results = run_all_queries(connection, PATHS.sql / "queries")
    finally:
        connection.close()

    report = render_query_catalogue(results)
    output = PATHS.reports / "sql" / "query_catalogue.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding="utf-8")
    logger.info("Wrote %s", output)

    failures = [r for r in results if not r.succeeded]
    if failures:
        logger.error("%d quer(ies) failed - not shipping broken SQL", len(failures))
        return 2

    logger.info("All %d queries executed successfully.", len(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
