"""Text normalisation rules.

Profiling measured **zero** whitespace and case defects in this source. These
rules still run, and still log, for two reasons: the source is a periodic
extract that may not stay clean, and a check that ran with a nil result is
evidence, whereas a check that was skipped is a gap. The audit log records the
difference.
"""

from __future__ import annotations

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)


def trim_whitespace(
    frame: pd.DataFrame, table: str, columns: list[str], log: TransformationLog
) -> pd.DataFrame:
    """Strip leading and trailing whitespace from the given text columns."""
    result = frame.copy()
    for column in columns:
        if column not in result.columns:
            continue
        original = result[column].astype("string")
        stripped = original.str.strip()
        affected = int((original != stripped).sum())
        result[column] = stripped
        log.record(
            rule_id="C-03",
            table=table,
            column=column,
            rule="Strip leading/trailing whitespace",
            rows_in=len(result),
            rows_affected=affected,
            note="No defects found" if affected == 0 else "Whitespace removed",
        )
    return result


def collapse_newlines(
    frame: pd.DataFrame, table: str, column: str, log: TransformationLog
) -> pd.DataFrame:
    """Flatten embedded newlines into a single-line, comma-separated value.

    Every provider address in this source spans two physical lines. Left as-is
    the value breaks CSV round-tripping, Excel cell display and Power BI table
    visuals. The original is preserved in ``<column>_Original`` so nothing is
    lost - the multi-line form is the operationally useful one for a delivery
    rider, even though the flattened form is the analytically useful one.
    """
    result = frame.copy()
    original = result[column].astype("string")
    affected = int(original.str.contains("\n", na=False).sum())

    result[f"{column}_Original"] = original
    result[column] = original.str.replace(r"\s*\n\s*", ", ", regex=True).str.strip()

    log.record(
        rule_id="C-04",
        table=table,
        column=column,
        rule="Collapse embedded newlines to single line",
        rows_in=len(result),
        rows_affected=affected,
        note=f"Original retained in {column}_Original",
    )
    return result


def standardise_category(
    frame: pd.DataFrame, table: str, column: str, log: TransformationLog
) -> pd.DataFrame:
    """Title-case a categorical column so that grouping is case-insensitive.

    Applied only to genuinely low-cardinality columns. Running it over free-text
    would silently rewrite proper nouns, which is why the caller - not this
    function - decides what counts as a category.
    """
    result = frame.copy()
    original = result[column].astype("string")
    folded = original.str.strip().str.title()
    affected = int((original != folded).sum())
    result[column] = folded

    log.record(
        rule_id="C-03",
        table=table,
        column=column,
        rule="Normalise category casing",
        rows_in=len(result),
        rows_affected=affected,
        note=(f"{original.nunique()} distinct before, {folded.nunique()} after"),
    )
    return result
