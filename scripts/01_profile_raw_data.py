#!/usr/bin/env python3
"""Phase 1 entry point: profile the raw source data.

Runs the full profiling suite over ``data/raw`` and writes three artefacts:

``reports/profiling/column_profiles.json``
    Machine-readable per-column statistics, suitable for diffing between runs
    to detect schema or distribution drift on a data refresh.

``reports/profiling/semantic_profile.json``
    Machine-readable fitness-for-purpose findings (SEM-xx).

``reports/profiling/data_profiling_report.md``
    The human-readable report reviewed as the Step 1 deliverable.

Usage
-----
    PYTHONPATH=src python3 scripts/01_profile_raw_data.py [--quiet]
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

# Allow execution as a plain script without installing the package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.config.paths import PATHS
from freshiq.ingestion.integrity import check_denormalisation_drift, check_relationships
from freshiq.ingestion.loader import load_raw_datasets
from freshiq.ingestion.profiler import profile_dataset
from freshiq.ingestion.semantics import run_semantic_profile
from freshiq.reporting.profile_report import render_profile_report
from freshiq.utils.io_utils import write_json
from freshiq.utils.logging_utils import configure_logging, get_logger

logger = get_logger("scripts.profile_raw_data")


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
    """Execute the profiling pipeline. Returns a POSIX exit code."""
    args = parse_args()
    log_path = configure_logging(
        level=logging.WARNING if args.quiet else logging.INFO,
        run_name="profile_raw_data",
    )
    logger.info("=" * 78)
    logger.info("FreshIQ | Phase 1 | Raw data profiling")
    logger.info("=" * 78)

    PATHS.ensure_directories()

    try:
        datasets = load_raw_datasets()
    except FileNotFoundError as exc:
        logger.error("Cannot profile: %s", exc)
        return 1

    # -- structural profiling ------------------------------------------------
    profiles = [profile_dataset(frame, name) for name, frame in datasets.items()]

    # -- relationships -------------------------------------------------------
    relationships = check_relationships(datasets)

    # Provider_Type is stored on both the listing and the provider. Proving the
    # two agree is what licenses dropping the copy in the star schema.
    drift_checks = [
        check_denormalisation_drift(
            datasets.food_listings,
            "Provider_ID",
            "Provider_Type",
            datasets.providers,
            "Provider_ID",
            "Type",
        ),
        check_denormalisation_drift(
            datasets.food_listings,
            "Provider_ID",
            "Location",
            datasets.providers,
            "Provider_ID",
            "City",
        ),
    ]

    # -- semantic profiling --------------------------------------------------
    semantics = run_semantic_profile(datasets)

    # -- persist -------------------------------------------------------------
    write_json(
        {
            "row_counts": datasets.row_counts,
            "datasets": [p.to_dict() for p in profiles],
            "relationships": [r.to_dict() for r in relationships],
            "denormalisation_drift": drift_checks,
        },
        PATHS.profiling / "column_profiles.json",
    )
    write_json(semantics, PATHS.profiling / "semantic_profile.json")

    report = render_profile_report(profiles, relationships, semantics, drift_checks)
    report_path = PATHS.profiling / "data_profiling_report.md"
    report_path.write_text(report, encoding="utf-8")
    logger.info("Wrote %s (%d lines)", report_path.name, report.count("\n") + 1)

    # -- run summary ---------------------------------------------------------
    counts = semantics["severity_counts"]
    logger.info("-" * 78)
    logger.info(
        "Structural: %d rows profiled | %d duplicate rows | %d orphan foreign keys",
        sum(p.row_count for p in profiles),
        sum(p.duplicate_row_count for p in profiles),
        sum(r.orphan_count for r in relationships),
    )
    logger.info(
        "Semantic:   %d CRITICAL | %d HIGH | %d MEDIUM | %d INFO",
        counts["CRITICAL"],
        counts["HIGH"],
        counts["MEDIUM"],
        counts["INFO"],
    )
    if log_path:
        logger.info("Run log: %s", log_path)
    logger.info("Phase 1 profiling complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
