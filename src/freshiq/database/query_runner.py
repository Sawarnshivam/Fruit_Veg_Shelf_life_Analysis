"""Execute and verify the SQL query library.

Every query in ``sql/queries/`` is run against the built database. A query that
does not execute, or that returns nothing when it should return rows, is a
broken deliverable - shipping SQL that was never run is how a portfolio project
falls apart in an interview.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

_QUERY_MARKER = re.compile(r"^--\s*@query:\s*(\S+)\s*$", re.MULTILINE)
_QUESTION_MARKER = re.compile(r"^--\s*@question:\s*(.+)$", re.MULTILINE)


@dataclass
class Query:
    """One named business query."""

    name: str
    question: str
    sql: str
    source_file: str


@dataclass
class QueryResult:
    """Outcome of executing a query."""

    query: Query
    succeeded: bool
    row_count: int
    columns: list[str]
    error: str | None = None
    preview: pd.DataFrame | None = None


def parse_query_file(path: Path) -> list[Query]:
    """Split a .sql file into individually executable queries."""
    text = path.read_text(encoding="utf-8")
    markers = list(_QUERY_MARKER.finditer(text))

    queries: list[Query] = []
    for index, marker in enumerate(markers):
        start = marker.end()
        end = markers[index + 1].start() if index + 1 < len(markers) else len(text)
        block = text[start:end].strip()

        question_match = _QUESTION_MARKER.search(block)
        question = question_match.group(1).strip() if question_match else ""

        # Strip the marker comments; keep explanatory comments in the SQL.
        sql = _QUESTION_MARKER.sub("", block).strip()
        if sql:
            queries.append(
                Query(
                    name=marker.group(1),
                    question=question,
                    sql=sql,
                    source_file=path.name,
                )
            )
    return queries


def load_all_queries(query_dir: Path) -> list[Query]:
    """Load every query from every .sql file in a directory."""
    queries: list[Query] = []
    for path in sorted(query_dir.glob("*.sql")):
        found = parse_query_file(path)
        queries.extend(found)
        logger.info("Parsed %-32s %2d queries", path.name, len(found))
    return queries


def run_query(connection: sqlite3.Connection, query: Query) -> QueryResult:
    """Execute one query and capture the outcome."""
    try:
        frame = pd.read_sql_query(query.sql, connection)
    except Exception as exc:  # noqa: BLE001 - the failure detail is the point
        logger.error("FAILED %-38s %s", query.name, exc)
        return QueryResult(
            query=query,
            succeeded=False,
            row_count=0,
            columns=[],
            error=str(exc),
        )

    return QueryResult(
        query=query,
        succeeded=True,
        row_count=len(frame),
        columns=list(frame.columns),
        preview=frame.head(5),
    )


def run_all_queries(
    connection: sqlite3.Connection, query_dir: Path
) -> list[QueryResult]:
    """Execute the whole library and log a summary."""
    queries = load_all_queries(query_dir)
    results = [run_query(connection, query) for query in queries]

    failed = [r for r in results if not r.succeeded]
    empty = [r for r in results if r.succeeded and r.row_count == 0]

    logger.info(
        "Executed %d queries: %d succeeded, %d failed, %d returned no rows",
        len(results),
        len(results) - len(failed),
        len(failed),
        len(empty),
    )
    for result in failed:
        logger.error("  FAILED: %s - %s", result.query.name, result.error)
    for result in empty:
        logger.warning("  EMPTY:  %s", result.query.name)

    return results
