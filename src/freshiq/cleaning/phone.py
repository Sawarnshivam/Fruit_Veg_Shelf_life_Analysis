"""Phone number normalisation.

Profiling found 25 distinct format signatures across supplier contacts and 21
across demand-node contacts - ``(955)922-5295``, ``761.042.1570``,
``691-023-0094x856``, ``+1-234-567-8900x123`` and so on. Forty-two supplier
values additionally begin with a minus sign.

Normalisation reduces every shape to a comparable form so that duplicate
contact detection and contactability reporting become possible. The original
string is always retained: a phone number is operational data, and discarding
the form a human recorded would be destructive.
"""

from __future__ import annotations

import re

import pandas as pd

from freshiq.cleaning.audit import TransformationLog
from freshiq.utils.logging_utils import get_logger

logger = get_logger(__name__)

#: Trailing extension, e.g. "x856" or "ext. 123".
_EXTENSION_RE = re.compile(r"(?:x|ext\.?)\s*(\d+)\s*$", re.IGNORECASE)

#: Anything that is not a digit or a leading plus.
_NON_DIGIT_RE = re.compile(r"[^\d]")

#: Plausible national-number length band. Below this a value is a placeholder
#: or a truncation; above it, two numbers have been concatenated.
MIN_DIGITS = 10
MAX_DIGITS = 15


def split_extension(value: str) -> tuple[str, str | None]:
    """Split a raw phone string into (base number, extension)."""
    match = _EXTENSION_RE.search(value or "")
    if not match:
        return value, None
    return value[: match.start()], match.group(1)


def normalise_phone(value: str | None) -> tuple[str | None, str | None, bool]:
    """Reduce a raw phone string to (digits, extension, is_valid).

    A leading ``-`` is treated as a formatting artefact rather than a negative
    number: these are phone numbers, and no reading of the data makes a
    negative one meaningful.
    """
    if value is None or pd.isna(value) or not str(value).strip():
        return None, None, False

    raw = str(value).strip().lstrip("-")
    base, extension = split_extension(raw)
    digits = _NON_DIGIT_RE.sub("", base)

    if not digits:
        return None, extension, False

    is_valid = MIN_DIGITS <= len(digits) <= MAX_DIGITS
    return digits, extension, is_valid


def normalise_phone_column(
    frame: pd.DataFrame, table: str, column: str, log: TransformationLog
) -> pd.DataFrame:
    """Add normalised phone, extension and validity columns."""
    result = frame.copy()
    original = result[column].astype("string")

    parsed = original.map(normalise_phone)
    result[f"{column}_Normalised"] = pd.array([p[0] for p in parsed], dtype="string")
    result[f"{column}_Extension"] = pd.array([p[1] for p in parsed], dtype="string")
    result["Is_Contact_Valid"] = [p[2] for p in parsed]

    changed = int((result[f"{column}_Normalised"] != original).sum())
    invalid = int((~result["Is_Contact_Valid"]).sum())
    # Count input shapes so the log states what the rule actually collapsed.
    input_formats = int(
        original.map(lambda v: _NON_DIGIT_RE.sub("#", str(v))).nunique()
    )

    log.record(
        rule_id="C-05",
        table=table,
        column=column,
        rule="Normalise phone to digits, split extension, flag validity",
        rows_in=len(result),
        rows_affected=changed,
        note=(
            f"{input_formats} input formats reduced to digit strings; "
            f"{invalid} fail the {MIN_DIGITS}-{MAX_DIGITS} digit "
            "plausibility check"
        ),
    )
    return result
