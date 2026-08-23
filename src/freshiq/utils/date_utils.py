"""Explicit date parsing utilities.

Date handling in this project is deliberately explicit rather than inferred.
``claims.Timestamp`` arrives in two shapes, and ``pandas.to_datetime`` resolves
ambiguous values row by row - so a column mixing ``03-05-2025`` and
``3/14/2025`` can end up with part of the data read month-first and part
day-first. Nothing about that failure is visible downstream: row counts, null
counts and referential integrity all stay green while orders silently move by
up to eleven months.

Parsing against an ordered list of declared formats, then asserting that
nothing failed to parse, converts that silent corruption into a loud error.
"""

from __future__ import annotations

import pandas as pd

#: Formats observed in ``claims.Timestamp``, in precedence order.
#:
#: Month-first ordering is *proven* from the data, not assumed: across all
#: 1,000 rows the first component never exceeds 3 while the second exceeds 12
#: on 434 rows, so only a month-first reading is arithmetically consistent.
CLAIM_TS_FORMATS: tuple[str, ...] = (
    "%m-%d-%Y %H:%M",
    "%m/%d/%Y %H:%M",
)

#: Formats observed in ``food_listings.Expiry_Date``.
EXPIRY_FORMATS: tuple[str, ...] = ("%m/%d/%Y",)


def parse_datetime_multi(
    series: pd.Series, formats: tuple[str, ...]
) -> tuple[pd.Series, pd.Series]:
    """Parse a string series against several explicit formats.

    Each format is applied in turn to the values that have not yet parsed, so
    earlier formats take precedence over later ones.

    Parameters
    ----------
    series:
        Raw string values to parse.
    formats:
        Ordered ``strftime`` patterns to attempt.

    Returns
    -------
    (parsed, matched_format)
        ``parsed`` holds datetimes, with ``NaT`` where no format matched.
        ``matched_format`` records which pattern won for each row, which keeps
        the format mix auditable rather than invisible.

    """
    values = series.astype("string").str.strip()
    parsed = pd.Series(pd.NaT, index=values.index, dtype="datetime64[ns]")
    matched = pd.Series(pd.NA, index=values.index, dtype="string")

    for fmt in formats:
        pending = parsed.isna() & values.notna()
        if not pending.any():
            break
        attempt = pd.to_datetime(values[pending], format=fmt, errors="coerce")
        won = attempt.notna()
        parsed.loc[attempt.index[won]] = attempt[won]
        matched.loc[attempt.index[won]] = fmt

    return parsed, matched


def parse_or_raise(
    series: pd.Series, formats: tuple[str, ...], label: str
) -> pd.Series:
    """Parse a date series and refuse to continue if anything failed.

    Raises
    ------
    ValueError
        If any non-null value could not be parsed, quoting up to five offending
        values so the missing format can be added.

    """
    parsed, _ = parse_datetime_multi(series, formats)
    failed = parsed.isna() & series.astype("string").str.strip().notna()
    if failed.any():
        examples = series[failed].head(5).tolist()
        raise ValueError(
            f"{int(failed.sum())} value(s) in {label} matched none of the "
            f"declared formats {formats}. Examples: {examples}. "
            "Add the missing format rather than coercing these to NaT - a "
            "silently dropped date biases every date-based KPI."
        )
    return parsed
