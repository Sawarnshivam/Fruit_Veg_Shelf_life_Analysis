#!/usr/bin/env python3
"""Phase 6 entry point: KPIs, summaries, figures and the Excel workbook.

Usage
-----
    PYTHONPATH=src python3 scripts/06_run_analytics.py [--quiet]
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.analytics.pipeline import run_analytics, write_analytics
from freshiq.cleaning.pipeline import run_cleaning_pipeline
from freshiq.config.paths import PATHS
from freshiq.features.pipeline import run_feature_pipeline
from freshiq.ingestion.loader import load_raw_datasets
from freshiq.reporting.excel_export import build_workbook
from freshiq.reporting.figures import generate_all
from freshiq.reporting.kpi_report import render_kpi_catalogue
from freshiq.utils.logging_utils import configure_logging, get_logger

logger = get_logger("scripts.run_analytics")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet", action="store_true", help="Suppress INFO logging.")
    return parser.parse_args()


def main() -> int:
    """Run the analytics layer. Returns a POSIX exit code."""
    args = parse_args()
    configure_logging(
        level=logging.WARNING if args.quiet else logging.INFO,
        run_name="run_analytics",
    )
    logger.info("=" * 78)
    logger.info("FreshIQ | Phase 6 | Analytics, KPIs and reporting")
    logger.info("=" * 78)

    PATHS.ensure_directories()

    try:
        cleaned = run_cleaning_pipeline(load_raw_datasets())
        features = run_feature_pipeline(cleaned)
        result = run_analytics(features)
    except (FileNotFoundError, ValueError) as exc:
        logger.error("Analytics failed: %s", exc)
        return 1

    write_analytics(result)

    generate_all(
        features.inventory,
        result.tables["Category Summary"],
        features.suppliers,
        features.daily_demand,
        PATHS.figures,
    )

    workbook = PATHS.reports / "excel" / "FreshIQ_Dashboard.xlsx"
    workbook.parent.mkdir(parents=True, exist_ok=True)
    build_workbook(result.kpi_values, result.tables, workbook)

    catalogue = render_kpi_catalogue(result.kpi_values)
    catalogue_path = PATHS.docs / "07_kpi_catalogue.md"
    catalogue_path.write_text(catalogue, encoding="utf-8")
    logger.info("Wrote %s", catalogue_path.name)

    supported = [v for v in result.kpi_values if v.kpi.supported]
    logger.info("-" * 78)
    logger.info(
        "%d KPIs defined | %d computed | %d declared unsupported",
        len(result.kpi_values),
        len(supported),
        len(result.kpi_values) - len(supported),
    )
    logger.info("Workbook: %s", workbook)
    logger.info("Phase 6 complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
