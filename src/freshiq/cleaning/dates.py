"""Date parsing rules for the cleaning pipeline.

Thin orchestration over :mod:`freshiq.utils.date_utils`. The important
behaviour lives there: parse against declared formats and refuse to continue if
anything fails, rather than coercing unparseable values to ``NaT``.
"""

from __future__ import annotations

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.date_utils import parse_datetime_multi, parse_or_raise
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def parse_date_column(
    frame: pd.DataFrame,
    table: str,
    column: str,
    formats: tuple[str, ...],
    log: TransformationLog,
    output_column: str | None = None,
) -> pd.DataFrame:
    """Parse a date column, asserting that every value matched a format."""
    result = frame.copy()
    target = output_column or column

    _, matched = parse_datetime_multi(result[column], formats)
    result[target] = parse_or_raise(result[column], formats, f"{table}.{column}")

    format_mix = {str(k): int(v) for k, v in matched.value_counts().items()}
    note = "; ".join(f"{fmt}: {n} rows" for fmt, n in format_mix.items())

    log.record(
        rule_id="C-02",
        table=table,
        column=column,
        rule="Parse to datetime against explicit formats",
        rows_in=len(result),
        rows_affected=len(result),
        note=f"0 unparsed. Format mix - {note}",
    )
    return result


def add_date_parts(
    frame: pd.DataFrame,
    table: str,
    column: str,
    log: TransformationLog,
    prefix: str,
) -> pd.DataFrame:
    """Derive calendar attributes used for grouping and joining to a date table.

    ``*_Date_Key`` is a ``YYYYMMDD`` integer - the conventional surrogate key
    for a date dimension, which sorts and joins as an integer while remaining
    human-readable in a query result.
    """
    result = frame.copy()
    values = pd.to_datetime(result[column])

    # Guard against silently overwriting an existing column. Deriving
    # ``Expiry_Date`` while a raw ``Expiry_Date`` string is still present would
    # replace the source of truth with a derived value and leave no trace of it
    # in the audit log - exactly the kind of invisible mutation this pipeline
    # exists to prevent.
    collisions = [
        name
        for name in (
            f"{prefix}_Date_Key",
            f"{prefix}_Date",
            f"{prefix}_Day_Name",
            f"{prefix}_Week",
            f"{prefix}_Is_Weekend",
        )
        if name in result.columns and name != column
    ]
    if collisions:
        raise ValueError(
            f"Deriving date parts for {table}.{column} would overwrite "
            f"existing column(s): {collisions}. Rename or drop them first so "
            "the replacement is explicit and auditable."
        )

    result[f"{prefix}_Date_Key"] = values.dt.strftime("%Y%m%d").astype("Int64")
    result[f"{prefix}_Date"] = values.dt.normalize()
    result[f"{prefix}_Day_Name"] = values.dt.day_name()
    result[f"{prefix}_Week"] = values.dt.isocalendar().week.astype("Int64")
    result[f"{prefix}_Is_Weekend"] = values.dt.dayofweek >= 5

    log.record(
        rule_id="C-02",
        table=table,
        column=column,
        rule=f"Derive calendar parts ({prefix}_Date_Key, day, week, weekend)",
        rows_in=len(result),
        rows_affected=len(result),
        note=f"Range {values.min().date()} to {values.max().date()}",
    )
    return result
