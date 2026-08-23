"""Shared pytest fixtures."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from freshiq.ingestion.loader import load_raw_datasets  # noqa: E402


@pytest.fixture(scope="session")
def raw_datasets():
    """The real source datasets, loaded once per test session."""
    return load_raw_datasets()


@pytest.fixture(scope="session")
def cleaned_datasets(raw_datasets):
    """The cleaned datasets, produced once per test session."""
    from freshiq.cleaning.pipeline import run_cleaning_pipeline

    return run_cleaning_pipeline(raw_datasets)


@pytest.fixture(scope="session")
def feature_datasets(cleaned_datasets):
    """The engineered feature datasets, produced once per test session."""
    from freshiq.features.pipeline import run_feature_pipeline

    return run_feature_pipeline(cleaned_datasets)


@pytest.fixture(scope="session")
def database(tmp_path_factory, feature_datasets):
    """A freshly built star-schema database, created once per test session."""
    import sqlite3

    from freshiq.database.builder import build_database

    target = tmp_path_factory.mktemp("db") / "freshiq_test.db"
    build_database(feature_datasets, database_path=target)

    connection = sqlite3.connect(target)
    connection.execute("PRAGMA foreign_keys = ON")
    yield connection
    connection.close()


@pytest.fixture(scope="session")
def analytics(feature_datasets):
    """Evaluated KPIs and summary tables, produced once per test session."""
    from freshiq.analytics.pipeline import run_analytics

    return run_analytics(feature_datasets)
