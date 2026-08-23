"""Build the FreshIQ analytical database from scratch.

Drops and recreates the whole model on every run. That is the right choice for
a batch analytical rebuild - it guarantees the database matches the current
schema and pipeline output exactly, with no possibility of leftover rows from a
previous shape of the model.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from freshiq.config.paths import PATHS, Paths
from freshiq.database.loader import DatabaseLoader
from freshiq.features.pipeline import FeatureDatasets
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

DATABASE_NAME = "freshiq.db"


def _execute_script(connection: sqlite3.Connection, path: Path) -> None:
    """Run a .sql file against the connection."""
    if not path.exists():
        raise FileNotFoundError(f"SQL script not found: {path}")
    connection.executescript(path.read_text(encoding="utf-8"))
    logger.info("Executed %s", path.name)


def build_database(
    features: FeatureDatasets,
    paths: Paths = PATHS,
    database_path: Path | None = None,
) -> tuple[Path, dict[str, int]]:
    """Create the schema, load the data, then create the views.

    Views are created *after* loading so that any view referencing a column that
    no longer exists fails loudly at build time rather than silently at query
    time.

    Returns
    -------
    (path, row_counts)
        Where the database was written and how many rows each table holds.

    """
    target = database_path or (paths.data / DATABASE_NAME)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()
        logger.info("Removed existing database at %s", target)

    connection = sqlite3.connect(target)
    try:
        connection.execute("PRAGMA foreign_keys = ON")

        _execute_script(connection, paths.sql / "ddl" / "schema.sql")
        counts = DatabaseLoader(connection).load_all(features)
        _execute_script(connection, paths.sql / "views" / "analytical_views.sql")
        connection.commit()

        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        if violations:
            raise ValueError(f"Foreign key violations after load: {violations[:5]}")

        logger.info("Database built at %s", target)
        logger.info("Row counts: %s", counts)
    finally:
        connection.close()

    return target, counts
