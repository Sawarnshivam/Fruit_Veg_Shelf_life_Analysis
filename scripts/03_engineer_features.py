#!/usr/bin/env python3
"""Phase 3 entry point: engineer business features.

Runs cleaning, then feature engineering, and writes analytics-ready tables to
``data/processed/``.

Usage
-----
    PYTHONPATH=src python3 scripts/03_engineer_features.py [--quiet]
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.cleaning.pipeline import run_cleaning_pipeline
from freshiq.config.paths import PATHS
from freshiq.features.pipeline import run_feature_pipeline, write_feature_datasets
from freshiq.ingestion.loader import load_raw_datasets
from freshiq.utils.logging_utils import configure_logging, get_logger

logger = get_logger("scripts.engineer_features")


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiet", action="store_true", help="Suppress INFO logging.")
    return parser.parse_args()


def main() -> int:
    """Execute the feature pipeline. Returns a POSIX exit code."""
    args = parse_args()
    log_path = configure_logging(
        level=logging.WARNING if args.quiet else logging.INFO,
        run_name="engineer_features",
    )
    logger.info("=" * 78)
    logger.info("FreshIQ | Phase 3 | Feature engineering")
    logger.info("=" * 78)

    PATHS.ensure_directories()

    try:
        cleaned = run_cleaning_pipeline(load_raw_datasets())
        features = run_feature_pipeline(cleaned)
    except (FileNotFoundError, ValueError) as exc:
        logger.error("Feature engineering aborted: %s", exc)
        return 1

    write_feature_datasets(features)

    health = features.health
    logger.info("-" * 78)
    logger.info(
        "Business Health Score: %s (%s)",
        health["Business_Health_Score"],
        health["Health_Band"],
    )
    logger.info(
        "  fill rate %.1f%% | waste rate %.1f%% | freshness %.1f | supplier %.1f",
        health["Component_Fill_Rate"],
        health["Component_Waste_Rate"],
        health["Component_Freshness"],
        health["Component_Supplier_Quality"],
    )
    logger.info(
        "Estimated (modelled, A-04/A-05): revenue %.0f | waste cost %.0f | "
        "lost revenue %.0f",
        features.inventory["Estimated_Revenue"].sum(),
        features.inventory["Estimated_Waste_Cost"].sum(),
        features.inventory["Estimated_Lost_Revenue"].sum(),
    )
    logger.info("Feature tables: %s", features.row_counts)
    if log_path:
        logger.info("Run log: %s", log_path)
    logger.info("Phase 3 feature engineering complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
