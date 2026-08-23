"""Type coercion.

The ingestion layer reads every column as ``str`` on purpose, so that the
profiler observes the data exactly as stored rather than as pandas guessed it.
Coercion is therefore a *cleaning* decision made here, once, explicitly.

Failures are raised rather than coerced to null. A key that will not parse as an
integer is a structural problem worth stopping the pipeline for; quietly turning
it into ``NaN`` would break a join downstream with no trace of the cause.
"""

from __future__ import annotations

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def to_integer(
    frame: pd.DataFrame, table: str, columns: list[str], log: TransformationLog
) -> pd.DataFrame:
    """Coerce columns to nullable ``Int64``, raising if any value fails.

    Raises
    ------
    ValueError
        If a non-null value cannot be parsed as an integer.

    """
    result = frame.copy()
    for column in columns:
        if column not in result.columns:
            continue
        source = result[column].astype("string")
        parsed = pd.to_numeric(source, errors="coerce").astype("Int64")

        failed = parsed.isna() & source.notna() & (source.str.strip() != "")
        if failed.any():
            examples = source[failed].head(5).tolist()
            raise ValueError(
                f"{int(failed.sum())} value(s) in {table}.{column} are not "
                f"integers. Examples: {examples}. Refusing to coerce to null - "
                "a lost key silently breaks every join built on it."
            )

        result[column] = parsed
        log.record(
            rule_id="C-01",
            table=table,
            column=column,
            rule="Coerce to Int64",
            rows_in=len(result),
            rows_affected=len(result),
            note="All values parsed",
        )
    return result


def to_category(
    frame: pd.DataFrame, table: str, columns: list[str], log: TransformationLog
) -> pd.DataFrame:
    """Convert low-cardinality text columns to the pandas ``category`` dtype.

    Beyond the memory saving, this makes an invalid value a visible error at
    assignment rather than a silently accepted new group in a report.
    """
    result = frame.copy()
    for column in columns:
        if column not in result.columns:
            continue
        distinct = int(result[column].nunique())
        result[column] = result[column].astype("category")
        log.record(
            rule_id="C-01",
            table=table,
            column=column,
            rule="Convert to category dtype",
            rows_in=len(result),
            rows_affected=len(result),
            note=f"{distinct} distinct levels",
        )
    return result
